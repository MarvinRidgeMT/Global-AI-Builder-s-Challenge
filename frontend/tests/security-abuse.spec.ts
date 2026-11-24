import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// S4: what a patient sees when the public demo is protecting itself. Rate limited: a wait, then retry.
// AI paused (daily budget or kill switch): an honest notice, typing it in, and the sample bill. API mocked.

async function config(page: Page, aiPaused: boolean) {
  await page.route("**/api/config", (route) =>
    route.fulfill({ json: { success: true, data: { live_mode: false, ai_paused: aiPaused }, error: null } }),
  );
}

async function billRead(page: Page, status: number, code: string, headers: Record<string, string> = {}) {
  await page.route("**/api/bill/read", (route) =>
    route.fulfill({
      status,
      headers,
      json: { success: false, data: null, error: "x", detail: "x", code },
    }),
  );
}

async function noSeriousAxe(page: Page, label: string) {
  await page.waitForTimeout(700); // let entrance animations settle before measuring colors
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(serious, `${label}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
}

/** Keyboard, not a pointer click: at 390px the sticky header can sit over this button mid-scroll. */
async function pressSample(page: Page) {
  const sample = page.getByRole("button", { name: "Try a sample bill" });
  await sample.focus();
  await page.keyboard.press("Enter");
}

async function toUpload(page: Page) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
}

test("AI paused: the upload step says so up front, in English and Spanish", async ({ page }) => {
  await config(page, true);
  await toUpload(page);
  const notice = page.getByRole("alert").filter({ hasText: "Reading with AI is paused for now" });
  await expect(notice).toBeVisible();
  await expect(notice).toContainText("The sample bill still works");
  await noSeriousAxe(page, "upload paused EN");
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(page.getByRole("alert").filter({ hasText: "La lectura con IA está en pausa por ahora" })).toBeVisible();
  await noSeriousAxe(page, "upload paused ES");
});

test("AI not paused: no notice on the upload step", async ({ page }) => {
  await config(page, false);
  await toUpload(page);
  await expect(page.getByRole("heading", { name: "Add your bill" })).toBeVisible();
  await expect(page.getByText("Reading with AI is paused for now")).toHaveCount(0);
});

test("AI paused during a read: type it in or go back to the sample, never 'try again'", async ({ page }) => {
  await config(page, false);
  await billRead(page, 503, "ai_paused");
  await toUpload(page);
  await pressSample(page);
  const banner = page.getByRole("alert").filter({ hasText: "Reading with AI is paused for now" });
  await expect(banner).toBeVisible();
  await expect(banner.getByRole("button", { name: "Enter details by hand" })).toBeVisible();
  await expect(banner.getByRole("button", { name: "Try the sample bill" })).toBeVisible();
  await expect(banner.getByRole("button", { name: "Try again" })).toHaveCount(0);
  await noSeriousAxe(page, "read paused");
  await banner.getByRole("button", { name: "Enter details by hand" }).click();
  await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("We couldn't read your bill");
});

test("rate limited: shows the wait from Retry-After and offers a retry (EN + ES)", async ({ page }) => {
  await config(page, false);
  await billRead(page, 429, "rate_limited", { "Retry-After": "45" });
  await toUpload(page);
  await pressSample(page);
  const banner = page.getByRole("alert").filter({ hasText: "Please wait a moment" });
  await expect(banner).toContainText("Try again in 45 seconds.");
  await expect(banner.getByRole("button", { name: "Try again" })).toBeVisible();
  await noSeriousAxe(page, "rate limited EN");
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(page.getByRole("alert").filter({ hasText: "Espera un momento" })).toContainText("45 segundos");
});

test("rate limited for minutes: the wait is in minutes", async ({ page }) => {
  await config(page, false);
  await billRead(page, 429, "rate_limited", { "Retry-After": "300" });
  await toUpload(page);
  await pressSample(page);
  await expect(page.getByRole("alert").filter({ hasText: "Please wait a moment" })).toContainText(
    "Try again in 5 minutes.",
  );
});

test("/states shows both protection states", async ({ page }) => {
  await page.goto("/states");
  await expect(page.getByRole("heading", { name: "AI reading paused (daily limit or switched off)" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Too many requests from one place" })).toBeVisible();
  await expect(page.getByText("Try again in 45 seconds.").first()).toBeVisible();
});
