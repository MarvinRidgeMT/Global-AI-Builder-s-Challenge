import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { chooseSpanish, mockBaseApi } from "./fixtures";

// Rubric R2: an unseen hospital's policy, read live, shown split-screen (the real page with the quote boxed, next to
// the extracted rules), then household -> result -> packet. API mocked with the backend's real shapes
// (POST /api/policy/read and GET /api/policy/page from backend/tests/test_live_policy_page.py's setup).

const POLICY_URL = "https://www.bmhvt.org/patients-visitors/patient-information/pfs/charityfree_care/"; // in hand_check.json
const SLUG = "live-21d2d5fd6b0cd7c8";
const Q = {
  free: "Patients with household income at or below 200% of the Federal Poverty Guidelines will receive a 100% discount.",
  discount:
    "Patients with household income between 201% and 400% of the Federal Poverty Guidelines will receive a discount according to the sliding scale below.",
  assets: "Assets are not considered when determining eligibility.",
  residency: "Applicants must be residents of the State of Ohio.",
  window: "Patients may apply up to 240 days after the first post-discharge billing statement.",
};
const grounded = (value: unknown, quote: string, page: number, confidence: number) => ({
  value, source_quote: quote, page, confidence, status: "stated", verified: true, needs_checking: false, problems: [], sanity_messages: [],
});
const POLICY_READ = {
  success: true,
  data: {
    slug: SLUG,
    source: "live",
    hospital_name: "Unseen Valley Hospital",
    state: "OH",
    grounded: {
      free_care: grounded(200.0, Q.free, 2, 0.95),
      discount: grounded({ fpl_max_percent: 400.0, tiers: [] }, Q.discount, 2, 0.9),
      asset_test: grounded({ applies: false, details: null }, Q.assets, 1, 0.9),
      residency: grounded({ required: true, area: "State of Ohio" }, Q.residency, 1, 0.85),
      application_window: grounded({ days: 240, counted_from: "first_post_discharge_billing_statement" }, Q.window, 1, 0.9),
    },
    needs_checking: [],
    cached: false,
    seconds: 21.4,
    timings: { policy_read_s: 21.4 },
    beta: false,
  },
  error: null,
  source: "live",
  cached: [],
};
// A 1x1 white PNG stands in for the rendered page; size and boxes are from a real /api/policy/page answer.
const PIXEL = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=";
const page = (n: number) => ({
  success: true,
  data: { image: PIXEL, width: 1224, height: 1584, boxes: [{ x0: 97.0, y0: 111.6, x1: 1209.6, y1: 139.6 }], page: n, found: true },
  error: null,
});
const ELIGIBILITY = {
  success: true,
  data: {
    status: "likely_free",
    tier: null,
    evidence: { quote: Q.free, page: 2, confidence: 0.95, status: "stated", verified: true, source_url: null },
    caveats: ["You may need to live in: State of Ohio."],
    disclaimer: "Likely eligible, not a guarantee.",
    percent_of_fpl: 138.63,
    hospital_name: "Unseen Valley Hospital",
    source_url: null,
    engine: "rules",
    fpl_year: 2026,
  },
  error: null,
  source: "live",
  cached: [],
};

async function audit(p: Page, label: string) {
  await p.waitForTimeout(700);
  const results = await new AxeBuilder({ page: p }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, label).toEqual([]);
}

async function toReview(p: Page, lang: "en" | "es") {
  const pages: string[] = [];
  await mockBaseApi(p);
  await p.route("**/api/policy/read*", (route) => route.fulfill({ json: POLICY_READ }));
  await p.route("**/api/policy/page?*", (route) => {
    const url = new URL(route.request().url());
    pages.push(`${url.searchParams.get("slug")}:${url.searchParams.get("page")}`);
    return route.fulfill({ json: page(Number(url.searchParams.get("page"))) });
  });
  await p.route("**/api/eligibility", (route) => route.fulfill({ json: ELIGIBILITY }));
  await p.route("**/api/packet", (route) => route.fulfill({ status: 200, contentType: "application/pdf", body: "%PDF-1.4\n%%EOF" }));
  await p.emulateMedia({ reducedMotion: "reduce" });
  await p.goto("/");
  if (lang === "es") await chooseSpanish(p);
  const t = lang === "en"
    ? { cta: /check my bill/i, type: "Type it in instead", hospital: "Which hospital is this?", notListed: "My hospital isn't listed", find: "Next: find my hospital's policy", link: "Link to the policy", read: "Read this link" }
    : { cta: /revisar mi factura/i, type: "Escribirla a mano", hospital: "¿De qué hospital es?", notListed: "Mi hospital no está en la lista", find: "Siguiente: buscar la política de mi hospital", link: "Enlace a la política", read: "Leer este enlace" };
  await p.getByRole("button", { name: t.cta }).click();
  await p.getByRole("button", { name: t.type }).click();
  await p.getByRole("textbox", { name: "Hospital", exact: true }).fill("Unseen Valley Hospital");
  await p.getByRole("textbox", { name: lang === "en" ? "Account number" : "Número de cuenta" }).fill("UV-1002003");
  await p.getByRole("combobox", { name: t.hospital }).click();
  await p.getByRole("option", { name: t.notListed }).click();
  await p.getByRole("button", { name: t.find }).click();
  await p.getByRole("textbox", { name: t.link }).fill(POLICY_URL);
  await p.getByRole("button", { name: t.read }).click();
  return pages;
}

test("R2: unseen URL -> split-screen review -> household -> result -> packet", async ({ page: p }) => {
  const pages = await toReview(p, "en");
  const review = p.getByRole("region", { name: "Check the reader's work" });
  await expect(review).toBeVisible();
  // Left: the policy's own page with the first quote boxed. Right: rules, quotes, confidence.
  await expect(review.getByRole("img", { name: "Page 2 of Unseen Valley Hospital's financial assistance policy" })).toBeVisible();
  await expect(review.getByText("Page 2: the boxed lines are the quote.")).toBeVisible();
  await expect(review.locator(".lr-sheet rect")).toHaveCount(1);
  await expect(review.getByText(Q.free, { exact: false }).first()).toBeVisible();
  await expect(review.getByText("95% sure")).toBeVisible();
  // Nobody has filled checked_by in live_mode_check.csv yet, so no number is shown.
  await expect(p.getByTestId("hand-check-chip")).toHaveText("Hand-checked by the team: not yet checked");
  await audit(p, "live review EN");

  await review.getByRole("button", { name: "Where you live" }).click();
  await expect(review.getByText("Page 1: the boxed lines are the quote.")).toBeVisible();
  expect(pages).toEqual([`${SLUG}:2`, `${SLUG}:1`]);

  await p.getByRole("button", { name: "Continue" }).click();
  await p.getByRole("textbox", { name: "People in your household" }).fill("2");
  await p.getByLabel("Yearly household income, before taxes").fill("30,000");
  await p.getByRole("button", { name: "See my result" }).click();
  await expect(p.getByRole("heading", { name: "Likely free care" })).toBeVisible();
  const download = p.waitForEvent("download");
  await p.getByRole("button", { name: "Get my application" }).click();
  expect((await download).suggestedFilename()).toBe(`BillBack-application-${SLUG}.pdf`);
  await expect(p.getByText("Your application is ready")).toBeVisible();
});

test("R2: the review view in Spanish, axe clean", async ({ page: p }) => {
  await toReview(p, "es");
  await expect(p.getByRole("region", { name: "Revisa el trabajo del lector" })).toBeVisible();
  await expect(p.getByTestId("hand-check-chip")).toHaveText("Revisado a mano por el equipo: todavía no");
  await expect(p.getByText("Página 2: las líneas marcadas son la cita.")).toBeVisible();
  await audit(p, "live review ES");
});
