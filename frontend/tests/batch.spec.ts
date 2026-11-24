import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// Caseworker batch mode, end to end against the real backend in cache-only mode (DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1:
// the 8 fictional sample bills are read from cache/bills, no AI call). Driven with the keyboard (Enter on each control).

async function auditZero(page: Page, label: string) {
  await page.waitForTimeout(700); // let motion settle so axe measures final colors
  const results = await new AxeBuilder({ page }).include(".batch-table-wrap").include("main").analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE batch ${label}: ${results.violations.length} violations (${ids})`);
  expect(results.violations, `${label}: ${ids}`).toEqual([]);
}

async function press(page: Page, name: string | RegExp) {
  const control = page.getByRole("button", { name });
  await control.focus();
  await page.keyboard.press("Enter");
}

test("batch mode: 8 sample bills -> triage table -> review one -> result in the table -> one ZIP", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByLabel("I'm helping someone else").check();
  await press(page, /check my bill/i);
  await press(page, "Check several bills at once");
  await expect(page.getByRole("heading", { name: "Check several bills at once" })).toBeVisible();
  await expect(page.getByText(/this table lives only in this tab/i)).toBeVisible();

  await press(page, "Try a batch (8 sample bills)");
  const rows = page.locator("tbody tr.batch-row");
  await expect(rows).toHaveCount(8);
  await expect(page.getByText("All 8 bills read. Open each one to confirm it and see the result.")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator("tr.batch-ready")).toHaveCount(8);

  const first = rows.filter({ hasText: "bill_01_clean.jpg" });
  await expect(first).toContainText("USA Health");
  await expect(first).toContainText(/Apply by|At least until/);
  await expect(rows.filter({ hasText: "bill_06_crumpled.jpg" })).toContainText("Policy says uninsured only");

  await page.locator(".batch-table-wrap").screenshot({ path: test.info().outputPath("batch-table.png") });
  await auditZero(page, "table EN");
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(page.getByRole("heading", { name: "Revisar varias facturas a la vez" })).toBeVisible();
  await auditZero(page, "table ES");
  await page.getByRole("combobox", { name: "Idioma" }).selectOption("en");

  // Review opens the normal confirm flow for that bill.
  await press(page, "Review bill_01_clean.jpg");
  await press(page, "Looks right");
  await expect(page.getByRole("heading", { name: "About the person you're helping" })).toBeVisible();
  await page.getByLabel("Yearly household income, before taxes").fill("20,000");
  await press(page, "See my result");
  const resultHeading = page.getByRole("heading", { level: 1 });
  await expect(resultHeading).toHaveText(/They (likely|probably)|not clear enough/, { timeout: 20_000 });

  // Back to the table: the row now shows the engine's result for that case.
  await press(page, "Back to the batch (8 bills)");
  await expect(first).not.toContainText("Open the bill to see");
  await expect(first.locator("td").nth(4)).not.toHaveText("");
  await expect(rows.filter({ hasText: "bill_02_text.pdf" })).toContainText("Open the bill to see");

  const zip = page.waitForEvent("download");
  await press(page, "Download everything");
  expect((await zip).suggestedFilename()).toBe("BillBack-navigator-cases.zip");
  await expect(page.getByText("Packet downloaded")).toBeVisible();

  await press(page, "Clear this batch");
  await expect(rows).toHaveCount(0);
});
