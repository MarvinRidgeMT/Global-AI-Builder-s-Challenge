import { expect, type Page, type Route } from "@playwright/test";

// Response bodies copied from the real backend (DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1 DEMO_TRIGGERS=1, 2026-11-24),
// so the mocks have exactly the shapes the API sends. Every bill and hospital here is fictional test data.

/** POST /api/bill/read for frontend/public/samples/sample-bill-2.jpg (= sample_bills/bill_04_angled_blur.jpg). */
export const SAMPLE_2_BILL_READ = {
  success: true,
  data: {
    fields: {
      hospital_name: { value: "MARSHFIELD CLINIC HEALTH SYSTEM", confidence: 0.97, note: "", normalized: null },
      hospital_address: { value: "302 Birchwood Lane, Marshfield, WI 54449", confidence: 0.95, note: "", normalized: null },
      amount_due: { value: "$2,530.00", confidence: 0.98, note: "", normalized: 253000 },
      service_date: { value: "06/30/2026", confidence: 0.97, note: "", normalized: "2026-06-30" },
      account_number: { value: "MC-55203917", confidence: 0.97, note: "", normalized: null },
    },
    fields_to_confirm: [],
    seconds: 2.53,
    model: "claude-sonnet-5-5",
    cached: true,
  },
  error: null,
  source: "cache",
  cached: ["sample_bill"],
};

/** The same reading, as a live answer (what `_envelope(..., cached=[])` sends). */
export const SAMPLE_2_BILL_READ_LIVE = { ...SAMPLE_2_BILL_READ, source: "live", cached: [] };

export const MARSHFIELD_MATCH = {
  success: true,
  data: {
    slug: "marshfield-clinic-health-system",
    hospital_name: "Marshfield Clinic Health System",
    score: 100.0,
    matched: true,
    bill_state: "WI",
    reason: null,
  },
  error: null,
};

/** POST /api/eligibility, household 4, $99,000, WI (eval/data/households.json E2E-04). Trimmed of debug-only fields. */
export const MARSHFIELD_ELIGIBILITY = {
  success: true,
  data: {
    status: "likely_discounted",
    tier: {
      fpl_min_percent: 201.0,
      fpl_max_percent: 300.0,
      discount_type: "percent_off",
      value: 75.0,
      description: "75% discount for income 201%-300% FPL per Appendix A table",
    },
    evidence: {
      quote: "Clinics (Marshfield Clinic- freestanding clinic locations | 100% | 75% | 65% |",
      page: 11,
      confidence: 0.85,
      status: "stated",
      verified: true,
      source_url:
        "https://www.marshfieldclinic.org/-/media/marshfieldclinic/files/shared/financial-assistance-policy-english.pdf",
    },
    caveats: [
      "You may need to live in: MCHS service area (State of Wisconsin and the Upper Peninsula of Michigan) for non-emergent medically necessary services; not required for emergency services.",
      "The policy doesn't say anything about whether savings or property count.",
    ],
    disclaimer: "Likely eligible, not a guarantee.",
    percent_of_fpl: 300.0,
    hospital_name: "Marshfield Clinic Health System",
    source_url:
      "https://www.marshfieldclinic.org/-/media/marshfieldclinic/files/shared/financial-assistance-policy-english.pdf",
    engine: "rules",
    fpl_year: 2026,
    timings: { rules_s: 0.0009 },
  },
  error: null,
  source: "cache",
  cached: ["saved_policy"],
};

/**
 * POST /api/bill/read for frontend/public/samples/blurry-bill.jpg (= eval/data/bills/bill_12_very_blurry.jpg), read live.
 * Values, confidences and the photo check are the recorded live run in eval/results/bench_bill_reader.json
 * (amount_due's display text is that run's normalized 670000 cents); the shape is BillResult.to_dict().
 */
export const BLURRY_BILL_READ = {
  success: true,
  data: {
    fields: {
      hospital_name: { value: "ADENA HEALTH SYSTEM", confidence: 0.93, note: "", normalized: null },
      hospital_address: { value: null, confidence: 0.2, note: "", normalized: null },
      amount_due: { value: "$6,700.00", confidence: 0.75, note: "", normalized: 670000 },
      service_date: { value: null, confidence: 0.2, note: "", normalized: null },
      account_number: { value: null, confidence: 0.25, note: "", normalized: null },
    },
    fields_to_confirm: ["hospital_address", "amount_due", "service_date", "account_number"],
    seconds: 3.49,
    model: "claude-sonnet-5-5",
    quality: { ok: false, checked: true, reasons: ["blurry"], sharpness: 48.5, brightness: 211.9, width: 1600, height: 1999 },
    unreadable: true,
    weak_fields: ["hospital_address", "service_date", "account_number"],
    timings: { bill_read_s: 3.49 },
  },
  error: null,
  source: "live",
  cached: [],
};

/** 503 from /api/bill/read?simulate=ai_down with DEMO_TRIGGERS=1 (backend/demo_triggers.py), copied verbatim. */
export const BILL_AI_DOWN = {
  success: false,
  data: null,
  error: "the bill reader is busy right now; type the details in instead",
  code: "ai_unavailable",
  detail: "the bill reader is busy right now; type the details in instead",
  simulated: true,
  tries: 3,
};

/** 503 from /api/policy/read?simulate=ai_down with DEMO_TRIGGERS=1. */
export const POLICY_AI_DOWN = {
  success: false,
  data: null,
  error: "the policy reader is busy right now; try again or enter the limits by hand",
  code: "ai_unavailable",
  detail: "the policy reader is busy right now; try again or enter the limits by hand",
  simulated: true,
  tries: 3,
};

const ok = (data: unknown) => ({ json: { success: true, data, error: null } });

/** Everything the flow calls besides the step under test. Register specific routes AFTER this (last one wins). */
export async function mockBaseApi(page: Page, { liveMode = true }: { liveMode?: boolean } = {}) {
  await page.route("**/api/hospitals", (route) =>
    route.fulfill(ok([{ slug: "marshfield-clinic-health-system", name: "Marshfield Clinic Health System", state: "WI" }])),
  );
  await page.route("**/api/hospitals/search?*", (route) =>
    route.fulfill(ok([{ slug: "marshfield-clinic-health-system", name: "Marshfield Clinic Health System", state: "WI", city: "Marshfield" }])),
  );
  await page.route("**/api/hospitals/match", (route) => route.fulfill({ json: MARSHFIELD_MATCH }));
  await page.route("**/api/config", (route) => route.fulfill(ok({ live_mode: liveMode })));
  await page.route("**/api/eligibility", (route) => route.fulfill({ json: MARSHFIELD_ELIGIBILITY }));
  await page.route("**/api/schedule-h/**", (route) => route.fulfill({ status: 404, json: { detail: "not matched" } }));
  await page.route("**/api/policy/**", (route: Route) =>
    route.fulfill({ status: 404, json: { success: false, data: null, error: "not in test", code: "not_found" } }),
  );
}

/** Pick Spanish, retrying until React has hydrated (a change made before hydration is lost). */
export async function chooseSpanish(page: Page) {
  const select = page.getByRole("combobox", { name: "Language" });
  await expect(async () => {
    await select.selectOption("es");
    await expect(page.locator("html")).toHaveAttribute("lang", "es", { timeout: 1000 });
  }).toPass({ timeout: 20_000 });
}
