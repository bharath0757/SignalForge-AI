import { NextRequest, NextResponse } from "next/server";
const allowed = new Set([
  "health",
  "research",
  "shock",
  "ask",
  "ledger",
  "export/forecasts",
  "export/portfolio",
]);
async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  const route = path.join("/");
  if (!allowed.has(route))
    return NextResponse.json({ detail: "Unknown endpoint" }, { status: 404 });
  const origin = request.headers.get("origin");
  if (request.method === "POST" && origin) {
    let sameHost = false;
    try {
      const parsed = new URL(origin);
      sameHost =
        ["http:", "https:"].includes(parsed.protocol) &&
        parsed.origin === origin &&
        parsed.host === request.headers.get("host");
    } catch {
      // Malformed and opaque origins fail closed without becoming server errors.
    }
    if (!sameHost)
      return NextResponse.json(
        { detail: "Cross-origin request rejected" },
        { status: 403 },
      );
  }
  try {
    const reader = request.body?.getReader();
    const chunks: Uint8Array[] = [];
    let size = 0;
    if (reader) {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        size += value.length;
        if (size > 24000) {
          await reader.cancel();
          return NextResponse.json(
            { detail: "Request too large" },
            { status: 413 },
          );
        }
        chunks.push(value);
      }
    }
    const body =
      request.method === "POST"
        ? Buffer.concat(chunks).toString("utf8")
        : undefined;
    // Public UI never spends a server API key. Live inference uses the authenticated backend.
    if (body) {
      try {
        if (JSON.parse(body).live_ai)
          return NextResponse.json(
            {
              detail:
                "Live AI is available only through the authenticated research API.",
            },
            { status: 403 },
          );
      } catch {
        return NextResponse.json({ detail: "Invalid JSON" }, { status: 400 });
      }
    }
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (process.env.SIGNALFORGE_API_TOKEN)
      headers.Authorization = `Bearer ${process.env.SIGNALFORGE_API_TOKEN}`;
    const baseUrl = (
      process.env.API_BASE_URL || "http://127.0.0.1:8000"
    ).replace(/\/$/, "");
    const response = await fetch(`${baseUrl}/api/${route}`, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(120000),
    });
    return new NextResponse(response.body, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
        ...(response.headers.get("content-disposition")
          ? {
              "Content-Disposition": response.headers.get(
                "content-disposition",
              )!,
            }
          : {}),
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Research service unavailable. Start the backend and retry." },
      { status: 503 },
    );
  }
}
export const GET = proxy;
export const POST = proxy;
