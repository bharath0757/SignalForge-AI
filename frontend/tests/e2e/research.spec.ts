import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
test("research, citations, context, shocks, exports and accessibility", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?demo=1");
  await expect(page.getByRole("status")).toContainText("Research ready", {
    timeout: 45000,
  });
  await expect(
    page.getByText("every company, price and filing is synthetic", {
      exact: false,
    }),
  ).toBeVisible();
  const desktop = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(desktop.violations).toEqual([]);
  await page.screenshot({ path: "test-results/desktop.png", fullPage: true });
  await page.getByRole("link", { name: "Evidence & trust" }).click();
  await page
    .getByRole("button", { name: "Inspect original passage" })
    .first()
    .click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.locator("dialog mark")).not.toBeEmpty();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).not.toBeVisible();
  await expect(
    page.getByRole("button", { name: "Inspect original passage" }).first(),
  ).toBeFocused();
  await page.getByLabel("Horizon", { exact: true }).selectOption("3");
  await page.getByLabel("Explanation", { exact: true }).selectOption("hi");
  await page.getByRole("button", { name: "Apply context" }).click();
  await expect(
    page.getByRole("heading", { name: "शोध अनुमान, निवेश की सलाह नहीं" }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Paper portfolio", exact: true })
    .click();
  await expect(page.getByText("Minimum Cash", { exact: false })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export portfolio" }).click();
  expect((await download).suggestedFilename()).toBe("portfolio.json");
  await page.getByRole("link", { name: "Market Shock lab" }).click();
  for (const scenario of ["rate_hike", "fake_fraud", "poisoned_document"]) {
    await page.getByLabel("Scenario", { exact: true }).selectOption(scenario);
    await page
      .getByRole("button", { name: "Run scenario", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Scenario result" }),
    ).toBeVisible();
    if (scenario === "rate_hike")
      await expect(
        page.getByText("Admitted only inside", { exact: false }),
      ).toBeVisible();
    else
      await expect(
        page.getByText("Zero forecast weight", { exact: false }),
      ).toBeVisible();
  }
  await page.setViewportSize({ width: 375, height: 812 });
  await page.getByRole("link", { name: "Research overview" }).click();
  await page.screenshot({ path: "test-results/mobile.png", fullPage: true });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const mobile = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(mobile.violations).toEqual([]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.keyboard.press("Control+Home");
  await page.keyboard.press("Tab");
  expect(errors).toEqual([]);
});
test("public proxy blocks live spending and cross-origin requests", async ({
  request,
}) => {
  expect(
    (await request.post("/api/research", { data: { live_ai: true } })).status(),
  ).toBe(403);
  expect(
    (
      await request.post("/api/research", {
        headers: { Origin: "https://untrusted.example" },
        data: {},
      })
    ).status(),
  ).toBe(403);
  expect(
    (await request.post("/api/research", { data: "x".repeat(25000) })).status(),
  ).toBe(413);
});
test("backend failure is actionable", async ({ page }) => {
  await page.route("**/api/research", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({
        detail: "Research service unavailable. Start the backend and retry.",
      }),
    }),
  );
  await page.goto("/?demo=1");
  await expect(page.locator(".error-box[role=alert]")).toContainText(
    "Start the backend and retry",
  );
  await expect(
    page.getByRole("button", { name: "Retry research" }),
  ).toBeVisible();
});
