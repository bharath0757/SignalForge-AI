"""Bounded HTTP boundary for local research and an authenticated hosted API."""

import csv
import io
import secrets
import threading
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.config import Settings
from app.market_snapshot import MarketSnapshots, MarketUnavailable
from app.models import QuestionRequest, ResearchRequest, ShockRequest
from app.service import ResearchService

MAX_RATE_LIMIT_CLIENTS = 1000


def create_app(settings: Settings | None = None, service: ResearchService | None = None) -> FastAPI:
    config = settings or Settings()
    holder: dict[str, ResearchService] = {}
    slots = threading.BoundedSemaphore(2)
    arrivals: dict[str, deque[float]] = defaultdict(deque)
    snapshots = MarketSnapshots()
    market_lock = threading.Lock()
    market_engine: ResearchService | None = None

    def engine_for(request: ResearchRequest) -> ResearchService:
        nonlocal market_engine
        if request.data_source == "synthetic":
            return holder["service"]
        if not config.signalforge_market_enabled:
            raise HTTPException(503, "Market retrieval is not enabled by this server's operator.")
        data, sources = snapshots.get()
        with market_lock:
            if market_engine is None or market_engine.data is not data:
                market_engine = ResearchService(config, data, holder["service"].store)
                market_engine.source_status = sources
            return market_engine

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        holder["service"] = service or ResearchService(config)
        yield
        if service is None:
            holder["service"].store.close()

    app = FastAPI(title="SignalForge AI", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.signalforge_allowed_origins.split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def boundary(request: Request, call_next: Any) -> Response:
        if request.url.path != "/api/health":
            if config.signalforge_mode == "live":
                expected = config.signalforge_api_token.get_secret_value()
                header = request.headers.get("authorization", "")
                supplied = header[7:] if header.startswith("Bearer ") else ""
                if not expected or not secrets.compare_digest(supplied, expected):
                    return JSONResponse(
                        {"detail": "A configured server API token is required"}, status_code=401
                    )
            host = request.client.host if request.client else "unknown"
            now = time.monotonic()
            if len(arrivals) >= MAX_RATE_LIMIT_CLIENTS and host not in arrivals:
                # Reclaim expired clients without evicting anyone's active request budget.
                expired = [key for key, hits in arrivals.items() if now - hits[-1] > 60]
                for key in expired:
                    del arrivals[key]
                if len(arrivals) >= MAX_RATE_LIMIT_CLIENTS:
                    return JSONResponse({"detail": "Server busy; retry later"}, status_code=429)
            window = arrivals[host]
            while window and now - window[0] > 60:
                window.popleft()
            if len(window) >= 30:
                return JSONResponse(
                    {"detail": "Request limit reached; retry in one minute"},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
            window.append(now)
            if request.method == "POST":
                body = bytearray()
                async for chunk in request.stream():
                    body.extend(chunk)
                    if len(body) > 24000:
                        return JSONResponse({"detail": "Request exceeds 24 KB"}, status_code=413)
                request._body = bytes(body)
        response = await call_next(request)
        response.headers.update(
            {
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
                "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
            }
        )
        return response

    def run(request: ResearchRequest, operation: str = "research") -> dict[str, Any]:
        if request.live_ai and (
            config.signalforge_mode != "live" or not config.gemini_api_key.get_secret_value()
        ):
            raise HTTPException(
                503,
                "Live AI is not configured. Use offline analysis or configure Gemini server-side.",
            )
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Two analyses are already running; retry shortly")
        try:
            engine = engine_for(request)
            if operation == "shock" and isinstance(request, ShockRequest):
                return engine.shock(request)
            return engine.research(request)
        except MarketUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        finally:
            slots.release()

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "SignalForge AI",
            "mode": config.signalforge_mode,
            "live_ai_configured": bool(config.gemini_api_key.get_secret_value()),
            "data_mode": holder["service"].data.mode,
            "default_symbol": holder["service"].data.companies[0].symbol,
            "market_enabled": config.signalforge_market_enabled,
            "market_default_symbol": "HDFCBANK.NS",
        }

    @app.post("/api/research")
    def research(request: ResearchRequest) -> dict[str, Any]:
        return run(request)

    @app.post("/api/shock")
    def shock(request: ShockRequest) -> dict[str, Any]:
        return run(request, "shock")

    @app.post("/api/ask")
    def ask(request: QuestionRequest) -> dict[str, Any]:
        result = run(request)
        return holder["service"].answer(request.question, result)

    @app.get("/api/ledger")
    def ledger() -> list[dict[str, Any]]:
        return holder["service"].store.recent()

    @app.post("/api/export/{kind}")
    def export(kind: str, request: ResearchRequest) -> Response:
        if kind not in {"forecasts", "portfolio"}:
            raise HTTPException(404, "Unknown export")
        result = run(request)
        if kind == "portfolio":
            return JSONResponse(
                {"data_mode": result["data_mode"], "as_of": result["as_of"], **result["portfolio"]},
                headers={"Content-Disposition": 'attachment; filename="portfolio.json"'},
            )
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["symbol", "as_of", "horizon_sessions", "probability", "data_mode"])
        for row in result["forecasts"]:
            writer.writerow(
                [row["symbol"], result["as_of"], 20, row["probability"], result["data_mode"]]
            )
        return Response(
            buffer.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="forecasts.csv"'},
        )

    return app


app = create_app()
