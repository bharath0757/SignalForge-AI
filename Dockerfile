FROM ghcr.io/astral-sh/uv:0.13.12 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend ./backend
RUN useradd --create-home --uid 10001 appuser && mkdir /app/runtime && chown appuser /app/runtime
USER appuser
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/backend PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--limit-concurrency", "20", "--timeout-keep-alive", "5"]
