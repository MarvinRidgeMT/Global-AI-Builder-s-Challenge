import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page, type Route } from "@playwright/test";

// Caseworker batch mode, end to end against the real backend in cache-only mode (DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1).
// Hospital matching, policy facts, the rules engine and the packet are the real backend. Bill reads are answered here
// from the same cache/bills/<sha256>.json files the backend serves in demo mode: the per-IP bill_read rate limit
// (security S4: burst 10, then 1 a minute) would otherwise make the two Playwright projects starve each other.
// Driven with the keyboard (Enter on each control).

const REPO = path.resolve(__dirname, "../..");

/** What the backend returns for a sample bill in BILL_CACHE_ONLY mode (backend/app.py bill_read). */
function cachedRead(body: Buffer): unknown {
  const sha = crypto.createHash("sha256").update(body).digest("hex");
  const hit = JSON.parse(fs.readFileSync(path.join(REPO, "cache/bills", `${sha}.json`), "utf8"));
  return { success: true, data: { ...hit, cached: true }, error: null };
}

function fileBytes(route: Route): Buffer {
  // multipart/form-data: the file is the only part; cut it out between the part headers and the closing boundary.
  const raw = route.request().postDataBuffer() ?? Buffer.alloc(0);
  const start = raw.indexOf("\r\n\r\n") + 4;
  const end = raw.lastIndexOf(Buffer.from("\r\n--"));
  return raw.subarray(start, end);
}

async function serveCachedReads(page: Page, first429For?: string) {
  let sent429 = false;
  await page.route("**/api/bill/read*", async (route) => {
    const name = /filename="([^"]+)"/.exec(route.request().postDataBuffer()?.toString("latin1") ?? "")?.[1];
    if (first429For && name === first429For && !sent429) {
      sent429 = true;
      return route.fulfill({ status: 429, headers: { "Retry-After": "4" },
        json: { detail: "too many requests", success: false, data: null, error: "too many requests", code: "rate_limited" } });
    }
    return route.fulfill({ json: cachedRead(fileBytes(route)) });
  });
}

async function auditZero(page: Page, label: string) {
  await page.waitForTimeout(700); // let motion settle so axe measures final colors
  const results = await new AxeBuilder({ page }).include(".batch-table-wrap").include("main").analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE batch ${label}: ${results.violations.length} violations (${ids})`);
  expect(results.violations, `${label}: ${ids}`).toEqual([]);
}

/** Keyboard only: focus the control, make sure it really has focus (each step moves focus to its heading as it
 * appears, and async content can re-render a control), then press Enter. */
async function press(page: Page, name: string | RegExp) {
  const control = page.getByRole("button", { name });
  await expect(control).toBeEnabled();
  await expect(async () => {
    await control.focus();
    await expect(control).toBeFocused({ timeout: 500 });
  }).toPass({ timeout: 10_000 });
  await page.keyboard.press("Enter");
}

test("batch mode: 8 sample bills -> triage table -> review one -> result in the table -> one ZIP", async ({ page }) => {
  await serveCachedReads(page);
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
  await expect(page.getByText(/We think this is/)).toBeVisible(); // the hospital match has resolved
  await press(page, "Looks right");
  await expect(page.getByRole("heading", { name: "About the person you're helping" })).toBeVisible();
  await page.getByLabel("Yearly household income, before taxes").fill("20,000");
  await press(page, "See their result");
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

test("a 429 with Retry-After makes that row wait, then read; the rest of the batch keeps going", async ({ page }) => {
  await serveCachedReads(page, "bill_03_angled.jpg");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByLabel("I'm helping someone else").check();
  await press(page, /check my bill/i);
  await press(page, "Check several bills at once");
  await press(page, "Try a batch (8 sample bills)");
  const row = page.locator("tbody tr.batch-row").filter({ hasText: "bill_03_angled.jpg" });
  await expect(row).toContainText("Busy, trying again in 4 s", { timeout: 10_000 });
  await expect(page.getByText("All 8 bills read. Open each one to confirm it and see the result.")).toBeVisible({ timeout: 30_000 });
  await expect(row).toContainText("Fort HealthCare");
});
