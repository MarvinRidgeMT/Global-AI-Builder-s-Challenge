import fs from "node:fs";
import path from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { chooseSpanish, mockBaseApi } from "./fixtures";

// A hospital we have no policy for, but whose IRS filing (Schedule H) states its limits. The estimate is off by
// default (IRS_ESTIMATES), so the API is mocked here with answers captured from the real backend with it on:
// POST /api/hospitals/search, /api/policy/estimate and /api/eligibility for CCN 020024 (tests/data/irs-estimate.json).
const API = JSON.parse(fs.readFileSync(path.join(__dirname, "data", "irs-estimate.json"), "utf8")) as {
  search: unknown;
  estimate: { data: { slug: string } };
  eligibility: unknown;
};
const SLUG = API.estimate.data.slug;

async function audit(p: Page, label: string) {
  await p.waitForTimeout(700);
  const results = await new AxeBuilder({ page: p }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, label).toEqual([]);
}

async function toEstimateOffer(p: Page, lang: "en" | "es") {
  const estimateBodies: unknown[] = [];
  await mockBaseApi(p);
  await p.route("**/api/config", (route) =>
    route.fulfill({ json: { success: true, data: { live_mode: true, irs_estimates: true }, error: null } }),
  );
  await p.route("**/api/hospitals/search?*", (route) => route.fulfill({ json: API.search }));
  await p.route("**/api/policy/estimate", (route) => {
    estimateBodies.push(route.request().postDataJSON());
    return route.fulfill({ json: API.estimate });
  });
  await p.route("**/api/eligibility", (route) => route.fulfill({ json: API.eligibility }));
  await p.emulateMedia({ reducedMotion: "reduce" });
  await p.goto("/");
  if (lang === "es") await chooseSpanish(p);
  const t =
    lang === "en"
      ? { cta: /check my bill/i, type: "Type it in instead", hospital: "Which hospital is this?", find: "Next: find my hospital's policy" }
      : { cta: /revisar mi factura/i, type: "Escribirla a mano", hospital: "¿De qué hospital es?", find: "Siguiente: buscar la política de mi hospital" };
  await p.getByRole("button", { name: t.cta }).click();
  await p.getByRole("button", { name: t.type }).click();
  // The bill's own hospital box is left empty: the pick from the search is enough to find the filing.
  const search = p.getByRole("combobox", { name: t.hospital });
  await search.click();
  await search.fill("Central Peninsula");
  await p.getByRole("option", { name: /Central Peninsula General Hospital/ }).click();
  await p.getByRole("button", { name: t.find }).click();
  return estimateBodies;
}

test("IRS estimate: search chip -> offer -> estimate screen -> result says it is the tax filing, not the policy", async ({ page: p }) => {
  const bodies = await toEstimateOffer(p, "en");
  await expect(p.getByText("There's an estimate from this hospital's tax filing")).toBeVisible();
  await audit(p, "estimate offer EN");

  await p.getByRole("button", { name: "Use this estimate" }).click();
  // Only the CMS id: the name and state on the result come from the CMS record, never from the patient's box.
  expect(bodies).toEqual([{ ccn: "020024" }]);
  await expect(p.getByRole("heading", { name: "An estimate from the tax filing" })).toBeVisible();
  await expect(p.getByText("From the hospital's IRS tax filing (Form 990, Schedule H)").first()).toBeVisible();
  // Not the AI reader's output: no confidence chip, and not something the patient typed.
  await expect(p.getByText(/% sure/)).toHaveCount(0);
  await expect(p.getByText("You entered")).toHaveCount(0);
  await audit(p, "estimate screen EN");

  await p.getByRole("button", { name: "Continue" }).click();
  await p.getByRole("textbox", { name: "People in your household" }).fill("3");
  await p.getByLabel("Yearly household income, before taxes").fill("30,000");
  await p.getByRole("button", { name: "See my result" }).click();
  await expect(p.getByRole("heading", { name: "Likely free care" })).toBeVisible();
  await expect(p.getByText("IRS tax filing (an estimate, not its policy):")).toBeVisible();
  await expect(p.getByText("This is an estimate from the hospital's IRS tax filing, not its policy.")).toBeVisible();
  await expect(p.getByText("We read this policy just now.")).toHaveCount(0);
  await audit(p, "estimate result EN");
  expect(SLUG.startsWith("live-irs-")).toBe(true);
});

test("IRS estimate: the offer and estimate screen in Spanish, axe clean", async ({ page: p }) => {
  await toEstimateOffer(p, "es");
  await audit(p, "estimate offer ES");
  await p.getByRole("button", { name: "Usar esta estimación" }).click();
  await expect(p.getByText("De la declaración de impuestos del hospital al IRS (Formulario 990, Anexo H)").first()).toBeVisible();
  await audit(p, "estimate screen ES");
});
