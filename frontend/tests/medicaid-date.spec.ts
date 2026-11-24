import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";
import { medicaidRetroAlert } from "../lib/medicaid";

// Fixed clock: 38 days before the federal change. The sample bill's date of service is Aug 14, 2026 (inside the window).
const TODAY = new Date("2026-11-24T12:00:00");
const SAMPLE_SERVICE_DATE = "08/14/2026";

const eligibility = {
  status: "likely_free",
  tier: null,
  evidence: { quote: "Free care up to 200% FPG.", page: 3, confidence: 0.98, verified: true, status: "stated" },
  caveats: [],
  disclaimer: "Likely eligible — not a guarantee",
  percent_of_fpl: 130,
  hospital_name: "Adena Health System",
  source_url: null,
  engine: "test",
  fpl_year: 2026,
};

async function mockOhio(page: Page) {
  const ok = (data: unknown) => ({ json: { success: true, data, error: null } });
  await page.route("**/api/hospitals", (r) => r.fulfill(ok([{ slug: "adena-health-system", name: "Adena Health System", state: "OH" }])));
  await page.route("**/api/config", (r) => r.fulfill(ok({ live_mode: false })));
  await page.route("**/api/hospitals/match", (r) => r.fulfill(ok({ slug: "adena-health-system", matched: true })));
  await page.route("**/api/eligibility", (r) => r.fulfill(ok(eligibility)));
  await page.route("**/api/eob/compare", (r) => r.fulfill(ok({ matched_claim_index: 0, match_score: 100, discrepancies: [] })));
  await page.route("**/api/schedule-h/**", (r) => r.fulfill({ status: 404, json: { detail: "not matched" } }));
  await page.route("**/api/policy/**", (r) => r.fulfill({ status: 404, json: { detail: "not in test" } }));
}

async function audit(page: Page, label: string, include?: string) {
  await page.waitForTimeout(700); // let exit animations finish so axe does not measure blended colors
  const builder = new AxeBuilder({ page });
  const results = await (include ? builder.include(include) : builder).analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total (${ids})`);
  expect(results.violations, label).toEqual([]);
}

test("Ohio result: the date alert follows the verification gate, and the screen passes axe", async ({ page }) => {
  await page.clock.setFixedTime(TODAY);
  await mockOhio(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
  await page.getByRole("button", { name: "Try a sample with insurance", exact: true }).click();
  await page.getByRole("button", { name: "It's right" }).click();
  await page.getByRole("button", { name: "Looks right" }).click();
  await page.getByRole("button", { name: "Compare bill and insurance" }).click();
  await page.getByLabel("Yearly household income, before taxes").fill("20,000");
  await page.getByRole("button", { name: "See my result" }).click();

  const referral = page.locator(".medicaid-referral");
  await expect(referral.getByRole("heading", { name: "You might also qualify for Medicaid" })).toBeVisible();
  await expect(referral.getByText(/This is a referral, not an eligibility decision/)).toBeVisible();

  const verified = medicaidRetroAlert("OH", 130, { serviceDate: SAMPLE_SERVICE_DATE, today: TODAY }) !== null;
  const banner = referral.locator(".medicaid-deadline");
  if (verified) {
    await expect(banner.getByText("Apply before January 1, 2027")).toBeVisible();
    await expect(banner.getByText("38 days left")).toBeVisible();
    await expect(page.getByText("Apply for Medicaid before Jan 1, 2027 (if the referral above applies)")).toBeVisible();
  } else {
    // TODO(B): once retroVerifiedBy is set for Ohio this branch stops running and the banner must show.
    await expect(banner).toHaveCount(0);
    await expect(page.locator(".follow-up-todo")).toHaveCount(0);
  }
  await audit(page, `Ohio result (${verified ? "verified" : "unverified"})`);
});

test("/states preview: banner, days left and reminder in EN and ES, axe clean", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/states");
  const banners = page.locator(".medicaid-deadline");
  await expect(banners).toHaveCount(2);
  await expect(banners.nth(0).getByText("Apply before January 1, 2027")).toBeVisible();
  await expect(banners.nth(0).getByText("38 days left")).toBeVisible();
  await expect(banners.nth(1).getByText("Solicita antes del 1 de enero de 2027")).toBeVisible();
  await expect(banners.nth(1).getByText("Quedan 38 días")).toBeVisible();

  const download = page.waitForEvent("download");
  await banners.nth(0).getByRole("button", { name: "Add a reminder to apply for Medicaid" }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe("BillBack-medicaid-reminder.ics");
  const ics = readFileSync(await file.path(), "utf8");
  expect(ics).toContain("DTSTART;VALUE=DATE:20261201");
  expect(ics).toContain("BEGIN:VEVENT");

  // Keyboard: Tab reaches the reminder button and shows a focus ring.
  const reminder = banners.nth(0).getByRole("button", { name: "Add a reminder to apply for Medicaid" });
  await reminder.focus();
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Tab");
  await expect(reminder).toBeFocused();
  await expect(page.locator(":focus-visible")).toHaveText("Add a reminder to apply for Medicaid");
  await audit(page, "/states Medicaid date alert", ".medicaid-referral:has(.medicaid-deadline)");
});
