import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// The backend decides whether a state's automatic-screening block is verified and in effect (pytest:
// backend/tests/test_presumptive.py). These tests check what the result screen does with each answer.

const FIXTURE_SCREENING = {
  summary_en: "Fixture law requires hospitals to check patients on public benefits for free care",
  summary_es: "La ley de ejemplo exige revisar a los pacientes con beneficios públicos",
  citation: "Fixture Code §1",
  url: "https://example.gov/fixture",
  effective: "2026-01-01",
  checked_on: "2026-11-24",
  verified_by: "test fixture",
};

const eligibility = {
  status: "likely_free",
  tier: null,
  evidence: { quote: "Free care up to 200% FPG.", page: 3, confidence: 0.98, verified: true, status: "stated" },
  caveats: [],
  disclaimer: "Likely eligible — not a guarantee",
  percent_of_fpl: 150,
  hospital_name: "Duke University Health System",
  source_url: null,
  engine: "test",
  fpl_year: 2026,
};

async function reachResult(page: Page, stateLaw: unknown) {
  const ok = (data: unknown) => ({ json: { success: true, data, error: null } });
  await page.route("**/api/hospitals", (r) => r.fulfill(ok([{ slug: "duke-university-health-system", name: "Duke University Health System", state: "NC" }])));
  await page.route("**/api/config", (r) => r.fulfill(ok({ live_mode: false })));
  await page.route("**/api/hospitals/match", (r) => r.fulfill(ok({ slug: "duke-university-health-system", matched: true })));
  await page.route("**/api/eligibility", (r) => r.fulfill(ok(eligibility)));
  await page.route("**/api/eob/compare", (r) => r.fulfill(ok({ matched_claim_index: 0, match_score: 100, discrepancies: [] })));
  await page.route("**/api/schedule-h/**", (r) => r.fulfill({ status: 404, json: { detail: "not matched" } }));
  // Catch-all first: Playwright tries the most recently added route first.
  await page.route("**/api/policy/**", (r) => r.fulfill({ status: 404, json: { detail: "not in test" } }));
  await page.route("**/api/policy/facts?*", (r) => r.fulfill(ok({
    hospital_name: "Duke University Health System", hospital_state: "NC", state_law: stateLaw,
    application_window: { days: 240, counted_from: "first_post_discharge_billing_statement", quote: "", page: null },
    presumptive_eligibility: null, has_page_images: false, source_url: null,
  })));

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
  await page.getByRole("button", { name: "Try a sample with insurance", exact: true }).click();
  await page.getByRole("button", { name: "It's right" }).click();
  await page.getByRole("button", { name: "Looks right" }).click();
  await page.getByRole("button", { name: "Compare bill and insurance" }).click();
  await page.getByLabel("Yearly household income, before taxes").fill("20,000");
  await page.getByRole("button", { name: "See my result" }).click();
  await expect(page.getByRole("heading", { name: "Likely free care" })).toBeVisible();
}

async function audit(page: Page, label: string, include?: string) {
  await page.waitForTimeout(700); // let exit animations finish so axe does not measure blended colors
  const builder = new AxeBuilder({ page });
  const results = await (include ? builder.include(include) : builder).analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total (${ids})`);
  expect(results.violations, label).toEqual([]);
}

test("verified screening law: the box shows with its citation, and the result passes axe in EN/ES", async ({ page }) => {
  await reachResult(page, {
    state: "NC", name_en: "North Carolina", name_es: "Carolina del Norte", presumptive_only: true,
    presumptive: FIXTURE_SCREENING,
  });
  const box = page.locator(".auto-screen-box");
  await expect(box.getByText("In North Carolina, hospitals may have to screen you for financial assistance automatically.")).toBeVisible();
  await expect(box.getByRole("link", { name: /Read the law \(Fixture Code §1\)/ })).toHaveAttribute("href", FIXTURE_SCREENING.url);
  await expect(box.getByText("Ask the billing office to screen you.")).toBeVisible();
  await expect(page.locator(".law-box:not(.auto-screen-box)")).toHaveCount(0); // presumptive-only: no base law box
  await audit(page, "result with screening EN");
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(box.getByText("Pide a la oficina de facturación que te evalúe.")).toBeVisible();
  await audit(page, "result with screening ES");
});

test("nothing verified: no screening box", async ({ page }) => {
  await reachResult(page, null);
  await expect(page.locator(".auto-screen-box")).toHaveCount(0);
});

test("/states preview: fictional fixture in EN and ES, axe clean", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/states");
  const boxes = page.locator(".auto-screen-box");
  await expect(boxes).toHaveCount(2);
  await expect(boxes.nth(0).getByText(/In Sample State, hospitals may have to screen you/)).toBeVisible();
  await expect(boxes.nth(1).getByText(/En Estado de Ejemplo/)).toBeVisible();
  await audit(page, "/states automatic screening", ".auto-screen-box");
});
