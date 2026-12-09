import { describe, expect, it, vi } from "vitest";
import { percent, dateLabel } from "../lib/utils";
import { api } from "../lib/api";
describe("research presentation", () => {
  it("formats probabilities without changing their meaning", () => {
    expect(percent(0.5234)).toBe("52.3%");
    expect(percent(0)).toBe("0%");
  });
  it("formats observation dates in a fixed timezone", () => {
    expect(dateLabel("2026-12-09")).toContain("2026");
  });
  it("reports API failures instead of inventing results", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({
          ok: false,
          json: async () => ({ detail: "Research service unavailable" }),
        }),
    );
    await expect(api("research", {})).rejects.toThrow(
      "Research service unavailable",
    );
    vi.unstubAllGlobals();
  });
});
