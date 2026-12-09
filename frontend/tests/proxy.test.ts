import { afterEach, expect, test, vi } from "vitest";
import { NextRequest } from "next/server";
import { POST } from "../app/api/[...path]/route";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

test.each([
  "not a URL",
  "null",
  "https://attacker.example",
  "ftp://localhost:3000",
  "http://localhost:3000/untrusted-path",
  "http://user@localhost:3000",
])("rejects untrusted Origin %s before calling the backend", async (origin) => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  const response = await POST(
    new NextRequest("http://localhost:3000/api/research", {
      method: "POST",
      headers: { origin, host: "localhost:3000" },
      body: "{}",
    }),
    { params: Promise.resolve({ path: ["research"] }) },
  );
  expect(response.status).toBe(403);
  expect(fetch).not.toHaveBeenCalled();
});

test.each(["http://backend.internal", "http://backend.internal/"])(
  "forwards research through service base %s",
  async (baseUrl) => {
    vi.stubEnv("API_BASE_URL", baseUrl);
    const fetch = vi.fn().mockResolvedValue(Response.json({ mode: "offline" }));
    vi.stubGlobal("fetch", fetch);
    const response = await POST(
      new NextRequest("http://localhost:3000/api/research", {
        method: "POST",
        headers: { origin: "http://localhost:3000", host: "localhost:3000" },
        body: "{}",
      }),
      { params: Promise.resolve({ path: ["research"] }) },
    );
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ mode: "offline" });
    expect(fetch).toHaveBeenCalledOnce();
    expect(fetch.mock.calls[0][0]).toBe("http://backend.internal/api/research");
  },
);
