import fs from "node:fs";
import path from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// The in-browser photo check on the SAME fixtures as the server's check (backend/tests/test_quality_fixtures.py):
// every case must get the server's verdict, and nothing is sent to /api/bill/read until the person decides.

const REPO = path.resolve(__dirname, "../..");
const shared = JSON.parse(fs.readFileSync(path.join(REPO, "backend/tests/fixtures/quality/cases.json"), "utf8")) as {
  cases: { file: string; ok: boolean; reasons: string[] }[];
};
const WORDS: Record<string, string> = { blurry: "blurry", too_small: "too small", dark: "too dark" };

async function openUpload(page: Page): Promise<string[]> {
  const billReads: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/api/bill/read")) billReads.push(req.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
  await expect(page.getByRole("heading", { name: "Add your bill" })).toBeVisible();
  return billReads;
}

const billInput = (page: Page) => page.locator('input[type="file"]').nth(1);

test("same verdict as the server on every shared fixture, and nothing is sent first", async ({ page }) => {
  const billReads = await openUpload(page);
  const readButton = page.getByRole("button", { name: "Read my bill" });

  for (const c of shared.cases) {
    const name = path.basename(c.file);
    await billInput(page).setInputFiles(path.join(REPO, c.file));
    await expect(page.getByText("Checking the photo…")).toBeHidden({ timeout: 15_000 });
    if (c.ok) {
      await expect(page.getByText(`Bill ready: ${name}`), name).toBeVisible();
      await expect(readButton, name).toBeEnabled();
    } else {
      const words = c.reasons.map((r) => WORDS[r]);
      await expect(page.getByRole("alert").filter({ hasText: "This photo looks" }), name).toContainText(words.join(" and "));
      await expect(readButton, name).toBeDisabled();
    }
    console.log(`PHOTO CHECK ${name}: browser ${c.ok ? "ok" : c.reasons.join("+")} (server: same, from cases.json)`);
  }
  expect(billReads, "a photo was sent before the person chose to").toEqual([]);
});

test("a poor photo: Retake or Use it anyway; axe 0 on the warning in EN and ES", async ({ page }) => {
  const billReads = await openUpload(page);
  await billInput(page).setInputFiles(path.join(REPO, "eval/data/bills/bill_12_very_blurry.jpg"));
  const warning = page.getByRole("alert").filter({ hasText: "This photo looks blurry" });
  await expect(warning).toBeVisible();
  await expect(page.getByRole("button", { name: "Retake the photo" })).toBeVisible();

  for (const lang of ["en", "es"] as const) {
    if (lang === "es") await page.getByRole("combobox", { name: "Language" }).selectOption("es");
    await page.waitForTimeout(500);
    const results = await new AxeBuilder({ page }).include("main").analyze();
    console.log(`AXE photo check ${lang}: ${results.violations.length} violations`);
    expect(results.violations.map((v) => v.id)).toEqual([]);
  }
  await expect(page.getByRole("button", { name: "Tomar otra foto" })).toBeVisible();
  await page.getByRole("combobox", { name: "Idioma" }).selectOption("en");

  await page.getByRole("button", { name: "Use this photo anyway" }).click();
  await expect(warning).toBeHidden();
  await expect(page.getByRole("button", { name: "Read my bill" })).toBeEnabled();
  expect(billReads).toEqual([]);
});
