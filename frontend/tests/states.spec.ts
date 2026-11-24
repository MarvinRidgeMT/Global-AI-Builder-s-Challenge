import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// D2: /states shows every StatusBanner variant, every failure state and the completion screen, in EN and ES,
// at desktop and 390 px (the two Playwright projects). axe must find 0 serious/critical issues in each view.

async function audit(page: Page, label: string) {
  await page.waitForTimeout(700);
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, `${label}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
}

const VIEWS = [
  { toggle: "English", lang: "en", done: "Likely a discount", saved: "Using saved results for speed (demo mode)" },
  { toggle: "Español", lang: "es", done: "Probablemente un descuento", saved: "Usamos resultados guardados para ir más rápido (modo de demostración)" },
] as const;

test("/states: every banner variant, failure state and the completion screen, EN and ES, axe clean", async ({ page }, info) => {
  await page.route("**/api/**", (route) => route.fulfill({ status: 404, json: { success: false, data: null, error: "states page", code: "not_found" } }));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/states");
  await expect(page.getByRole("heading", { name: "Every message and failure state" })).toBeVisible();

  for (const view of VIEWS) {
    await page.getByRole("button", { name: view.toggle, exact: true }).click();
    const column = page.locator(`.states-grid > [lang="${view.lang}"]`);
    for (const variant of ["info", "warning", "error", "success"]) {
      await expect(column.locator(`.status[data-variant="${variant}"]`).first()).toBeVisible();
    }
    await expect(column.getByRole("heading", { name: view.done })).toBeVisible();
    await expect(column.getByTestId("saved-results-badge").first()).toContainText(view.saved);
    await expect(column.getByTestId("demo-tools").first()).toBeVisible();
    await audit(page, `/states ${view.lang.toUpperCase()} ${info.project.name}`);
    await page.screenshot({ path: info.outputPath(`states-${view.lang}-${info.project.name}.png`), fullPage: true });
  }

  await page.getByRole("button", { name: "Both", exact: true }).click();
  await audit(page, `/states both ${info.project.name}`);
});
