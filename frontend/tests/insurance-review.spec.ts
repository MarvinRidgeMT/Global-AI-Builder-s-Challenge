import { expect, test, type Page } from "@playwright/test";

test.use({ timezoneId: "Pacific/Auckland" });

const field = (value: string, normalized: number | string | null, confidence = 0.96) => ({
  value, normalized, confidence, location: "page 1, claim table", note: "",
});

const billRead = {
  fields: {
    hospital_name: field("Adena Health System", null),
    hospital_address: field("272 Hospital Road, Chillicothe, OH", null),
    amount_due: field("$4,812.00", 481200),
    service_date: field("03/14/2026", "2026-03-14"),
    account_number: field("FAKE-123", null),
  },
  fields_to_confirm: [], seconds: 0.1, model: "test",
};

const eobRead = {
  document: {
    plan_name: field("Fictional Plan", null),
    claims: [{
      service_date: field("03/20/2026", "2026-03-20"),
      provider: field("Different Fictional Provider", null),
      billed_amount: field("$620.00", 62000),
      allowed_amount: field("$500.00", 50000),
      plan_paid: field("$0.00", 0),
      patient_responsibility: field("$620.00", 62000),
      deductible: field("$0.00", 0),
      copay: field("$0.00", 0),
      coinsurance: field("$0.00", 0),
      status: "denied", status_confidence: 0.96, status_location: "page 1, status",
      remark_codes: [{ code: "X1", text: "Printed explanation", confidence: 0.5, location: "page 1, remarks" }],
    }],
  },
  fields_to_confirm: ["claims.0.remark_codes.0"], seconds: 0.1, model: "test",
};

async function mockApi(page: Page) {
  await page.route("**/api/hospitals", (route) => route.fulfill({ json: { success: true, data: [{ slug: "adena-health-system", name: "Adena Health System", state: "OH" }], error: null } }));
  await page.route("**/api/config", (route) => route.fulfill({ json: { success: true, data: { live_mode: false }, error: null } }));
  await page.route("**/api/hospitals/match", (route) => route.fulfill({ json: { success: true, data: { slug: "adena-health-system", matched: true }, error: null } }));
  await page.route("**/api/bill/read", (route) => route.fulfill({ json: { success: true, data: billRead, error: null } }));
  await page.route("**/api/eob/read", (route) => route.fulfill({ json: { success: true, data: eobRead, error: null } }));
  await page.route("**/api/eligibility", (route) => route.fulfill({ json: { success: true, data: {
    status: "likely_free", tier: null,
    evidence: { quote: "Free care up to 200% FPG.", page: 3, confidence: 0.98, verified: true, status: "stated" },
    caveats: [], disclaimer: "Likely, not guaranteed", percent_of_fpl: 120,
    hospital_name: "Adena Health System", source_url: null, engine: "test", fpl_year: 2026,
  }, error: null } }));
  await page.route("**/api/schedule-h/**", (route) => route.fulfill({ status: 404, json: { detail: "not matched" } }));
  await page.route("**/api/policy/**", (route) => route.fulfill({ status: 404, json: { detail: "not in test" } }));
}

test("uncertain remarks can be confirmed and unmatched claims are not quoted", async ({ page }) => {
  await mockApi(page);
  let comparedServiceDate = "";
  await page.route("**/api/eob/compare", async (route) => {
    const body = route.request().postDataJSON();
    comparedServiceDate = body.bill.service_date;
    await route.fulfill({ json: { success: true, data: {
      matched_claim_index: null, match_score: 0,
      discrepancies: [{ code: "no_matching_claim", severity: "check", bill_value: "$4,812.00", eob_value: "No matching claim", bill_source: "bill total", eob_source: "insurance statement", claim_index: null }],
    }, error: null } });
  });

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
  const uploads = page.locator('input[type="file"]');
  await uploads.nth(0).setInputFiles({ name: "eob.png", mimeType: "image/png", buffer: Buffer.from("fictional eob") });
  await uploads.nth(1).setInputFiles({ name: "bill.png", mimeType: "image/png", buffer: Buffer.from("fictional bill") });
  await page.getByRole("button", { name: "Read my bill" }).click();
  await page.getByRole("button", { name: "Looks right" }).click();

  await expect(page.getByRole("heading", { name: "Check the insurance details" })).toBeVisible();
  const continueButton = page.getByRole("button", { name: "Compare bill and insurance" });
  await expect(continueButton).toBeDisabled();
  await expect(page.getByText("Remark or denial code 1")).toBeVisible();
  await page.getByRole("button", { name: "It's right" }).click();
  await expect(continueButton).toBeEnabled();
  await continueButton.click();

  await page.getByLabel("Yearly household income, before taxes").fill("18,000");
  await page.getByRole("button", { name: "See my result" }).click();
  const callScript = page.locator(".insurance-review .call-script");
  await expect(callScript).toContainText("not shown");
  await expect(callScript).not.toContainText("$620.00");
  expect(comparedServiceDate).toBe("2026-03-14");
});
