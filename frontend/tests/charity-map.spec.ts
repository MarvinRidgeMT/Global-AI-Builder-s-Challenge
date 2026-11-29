import { readFileSync } from "node:fs";
import path from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Locator, type Page } from "@playwright/test";

// The "Same bill, very different rules" map (docs/MAP_REDESIGN.md). Counts come from lib/map_data.json, never typed
// here. The API answers are copied from the real backend (2026-11-24), trimmed to the policies these tests open.

interface StateInfo {
  searchable: number;
  covered: number;
  policies: string[];
}
const DATA = JSON.parse(readFileSync(path.join(__dirname, "../lib/map_data.json"), "utf8")) as {
  states: Record<string, StateInfo>;
  points: { slug: string; name: string; state: string; city: string }[];
};
const CA = DATA.states.CA;
const GA = DATA.states.GA;
const count = (n: number) => n.toLocaleString("en");

const HOSPITALS = [
  { slug: "banner-health", name: "Banner Health", state: "AZ", source_url: "https://example.org/banner.pdf", free_max_percent: 200.0, discount_max_percent: 400.0 },
  { slug: "los-angeles-county-department-of-health-services", name: "Los Angeles County Department of Health Services", state: "CA", source_url: "https://example.org/la.pdf", free_max_percent: 200.0, discount_max_percent: 400.0 },
  { slug: "washington-hospital-healthcare-system", name: "Washington Hospital Healthcare System", state: "CA", source_url: "https://example.org/whhs.pdf", free_max_percent: 400.0, discount_max_percent: 400.0 },
  { slug: "emory-healthcare", name: "Emory Healthcare", state: "GA", source_url: "https://example.org/emory.pdf", free_max_percent: 200.0, discount_max_percent: 350.0 },
];

const EMORY_FACTS = {
  hospital_name: "Emory Healthcare",
  hospital_state: "GA",
  state_law: null,
  application_window: {
    days: 240,
    counted_from: "first_post_discharge_billing_statement",
    quote: "Patients will be allowed to apply for financial assistance for the later of 240 days after the",
    page: 6,
    status: "stated",
  },
  presumptive_eligibility: null,
  insured_patients_eligible: null,
  has_page_images: false,
  own_form: false,
  source_url: "https://example.org/emory.pdf",
};

async function mockApi(page: Page, { hospitals = true } = {}) {
  await page.route("**/api/config", (route) =>
    route.fulfill({ json: { success: true, data: { live_mode: false }, error: null } }),
  );
  await page.route("**/api/hospitals", (route) =>
    hospitals ? route.fulfill({ json: { success: true, data: HOSPITALS, error: null } }) : route.fulfill({ status: 503, json: {} }),
  );
  await page.route("**/api/policy/facts?*", (route) =>
    route.request().url().includes("slug=emory-healthcare")
      ? route.fulfill({ json: { success: true, data: EMORY_FACTS, error: null } })
      : route.fulfill({ status: 404, json: { detail: "not in the map fixture" } }),
  );
}

async function audit(page: Page, label: string) {
  await page.waitForTimeout(900); // let the springs settle so axe doesn't measure blended colors
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, `${label}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
}

async function openMap(page: Page): Promise<Locator> {
  await page.goto("/");
  const map = page.locator("section.charity-map");
  await map.scrollIntoViewIfNeeded();
  await expect(map.locator('path[data-state="CA"]')).toBeVisible({ timeout: 30_000 });
  return map;
}

const stateShape = (map: Locator, code: string) => map.locator(`path[data-state="${code}"]`);
const fullView = (map: Locator) => expect(map.locator(".us-map svg")).toHaveAttribute("viewBox", "0 0 975 610");

async function noSidewaysScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
}

test("click a state: panel with its policies and counts, Back returns to the full map", async ({ page }, info) => {
  await mockApi(page);
  const map = await openMap(page);
  await expect(map.getByRole("button", { name: /^California: free care up to 400% of the poverty line, a state law/ })).toBeVisible();
  await audit(page, `map default ${info.project.name}`);

  await stateShape(map, "CA").click();
  const panel = map.locator(".map-panel");
  await expect(panel.getByRole("heading", { name: "California" })).toBeFocused();
  await expect(panel).toContainText(`${count(CA.searchable)} hospitals you can search`);
  await expect(panel).toContainText(`${count(CA.covered)} covered by a policy we've read`);
  expect(CA.policies.length).toBe(3);
  for (const slug of CA.policies) {
    await expect(panel.getByText(DATA.points.find((p) => p.slug === slug)!.name, { exact: true })).toBeVisible();
  }
  await expect(panel.getByText("Free care: up to 400% of the poverty line")).toBeVisible();
  await expect(panel.getByRole("link", { name: /Read the full policy/ })).toHaveCount(3);
  await expect(panel.getByRole("link", { name: /Read the law/ })).toBeVisible();
  await expect(panel).toContainText("Information only, not legal advice.");
  await expect(panel.getByRole("button", { name: "Check my bill" })).toBeVisible();
  await expect(stateShape(map, "CA")).toHaveAttribute("aria-pressed", "true");
  await audit(page, `map state panel ${info.project.name}`);
  await noSidewaysScroll(page);

  await panel.getByRole("button", { name: "Back to the whole map" }).click();
  await expect(panel).toHaveCount(0);
  await expect(stateShape(map, "CA")).toBeFocused();
  await fullView(map);
});

test("zoom by the button and by a second click, open a dot, Back twice", async ({ page }, info) => {
  await mockApi(page);
  const map = await openMap(page);
  const panel = map.locator(".map-panel");
  const dots = map.locator("button.map-dot");

  // 1. the button in the panel
  await stateShape(map, "GA").click();
  await expect(dots).toHaveCount(0);
  await panel.getByRole("button", { name: "See hospitals on the map" }).click();
  await expect(dots).toHaveCount(DATA.points.filter((p) => p.state === "GA").length);
  await expect(map.locator(".us-map svg")).not.toHaveAttribute("viewBox", "0 0 975 610");
  await panel.getByRole("button", { name: "Back to the whole map" }).click();
  await fullView(map);

  // 2. a second click on the selected state
  await stateShape(map, "GA").click();
  await expect(panel).toContainText(`${count(GA.searchable)} hospitals you can search`);
  await stateShape(map, "GA").click({ force: true });
  const dot = map.getByRole("button", { name: "Emory Healthcare, Georgia: free care up to 200% of the poverty line" });
  await expect(dot).toBeVisible();
  await audit(page, `map zoomed ${info.project.name}`);

  await dot.click();
  await expect(panel.getByRole("heading", { name: "Emory Healthcare" })).toBeFocused();
  await expect(panel).toContainText("Atlanta, Georgia");
  await expect(panel).toContainText("Free care: up to 200% of the poverty line");
  await expect(panel).toContainText("Discounts: up to 350%");
  await expect(panel).toContainText("240 days, counted from the first bill sent after the patient leaves the hospital.");
  await expect(panel).toContainText("Patients will be allowed to apply for financial assistance");
  await expect(panel).toContainText("Page 6 of the policy");
  await audit(page, `map policy panel ${info.project.name}`);
  await noSidewaysScroll(page);

  await panel.getByRole("button", { name: "Back to Georgia" }).click();
  await expect(panel.getByRole("heading", { name: "Georgia" })).toBeVisible();
  await expect(dot).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await fullView(map);
});

test("keyboard only, through the Pick a state list", async ({ page }) => {
  await mockApi(page);
  const map = await openMap(page);
  const panel = map.locator(".map-panel");
  const pick = map.getByLabel("Pick a state");

  await pick.focus();
  await pick.selectOption({ label: "Georgia" }); // what typing "Georgia" in the focused list does
  await expect(panel.getByRole("heading", { name: "Georgia" })).toBeFocused();

  // Back link, policy link(s), then "See hospitals on the map": reach it with Tab alone.
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press("Tab");
    if (await panel.getByRole("button", { name: "See hospitals on the map" }).evaluate((el) => el === document.activeElement)) break;
  }
  await page.keyboard.press("Enter");
  const dot = map.getByRole("button", { name: /^Emory Healthcare, Georgia/ });
  await expect(dot).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(panel.getByRole("heading", { name: "Emory Healthcare" })).toBeFocused();

  await page.keyboard.press("Escape");
  await expect(dot).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(panel).toHaveCount(0);
  await expect(pick).toBeFocused();
  await expect(pick).toHaveValue("");

  // A state shape is a button too: Enter opens it, Enter again zooms in.
  await stateShape(map, "GA").focus();
  await page.keyboard.press("Enter");
  await expect(panel.getByRole("heading", { name: "Georgia" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(stateShape(map, "GA")).toBeFocused();

  // A territory has no shape on the map; the list still opens it.
  await pick.selectOption({ label: "Puerto Rico" });
  await expect(panel).toContainText(`You can still search all ${count(DATA.states.PR.searchable)} hospitals.`);
  await expect(panel.getByRole("button", { name: "Check my bill" })).toBeVisible();
});

test("390px: the panel is a bottom sheet, the map stays in view, no sideways scroll", async ({ page }, info) => {
  test.skip(info.project.name !== "phone-390", "phone layout only");
  await mockApi(page);
  const map = await openMap(page);
  await noSidewaysScroll(page);

  await stateShape(map, "CA").click();
  const panel = map.locator(".map-panel");
  await expect(panel.getByRole("heading", { name: "California" })).toBeFocused();
  await page.waitForTimeout(1200);
  const viewport = page.viewportSize()!;
  const sheet = (await panel.boundingBox())!;
  expect(Math.round(sheet.x)).toBe(0);
  expect(Math.round(sheet.width)).toBe(viewport.width);
  expect(Math.round(sheet.y + sheet.height)).toBe(viewport.height);
  expect(sheet.height).toBeLessThanOrEqual(viewport.height * 0.75 + 1);
  // The whole map sits above the sheet.
  const frame = (await map.locator(".us-map").boundingBox())!;
  expect(frame.y).toBeGreaterThanOrEqual(0);
  expect(frame.y + frame.height).toBeLessThanOrEqual(sheet.y + 1);
  // The sheet scrolls inside itself.
  expect(await panel.evaluate((el) => getComputedStyle(el).overflowY)).toBe("auto");
  await noSidewaysScroll(page);
  await audit(page, "map bottom sheet phone-390");

  await stateShape(map, "CA").click({ force: true });
  await expect(map.locator("button.map-dot")).toHaveCount(2);
  await noSidewaysScroll(page);

  await panel.getByRole("button", { name: "Back to the whole map" }).click();
  await expect(panel).toHaveCount(0);
  await fullView(map);
});

test("reduced motion: the layout changes at once", async ({ page }, info) => {
  await mockApi(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  const map = await openMap(page);
  const frame = map.locator(".map-frame");
  const stage = map.locator(".map-stage");
  const ratio = async () => (await frame.boundingBox())!.width / (await stage.boundingBox())!.width;

  await stateShape(map, "GA").click();
  // No waiting: the very next frame already has the final layout.
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  if (info.project.name === "desktop") expect(await ratio()).toBeCloseTo(0.6, 2);
  else expect(await ratio()).toBeCloseTo(1, 2);
  await expect(map.locator(".map-panel")).toHaveCSS("opacity", "1");

  await stateShape(map, "GA").click({ force: true });
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  const zoomed = await map.locator(".us-map svg").getAttribute("viewBox");
  expect(zoomed).not.toBe("0 0 975 610");
  await page.waitForTimeout(300);
  expect(await map.locator(".us-map svg").getAttribute("viewBox")).toBe(zoomed);
  await expect(map.locator("button.map-dot").first()).toHaveCSS("opacity", "1");

  await page.keyboard.press("Escape");
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  await expect(map.locator(".map-panel")).toHaveCount(0);
  expect(await ratio()).toBeCloseTo(1, 2);
  await fullView(map);
});

test("when /api/hospitals fails the map still draws and the panel says the limits couldn't load", async ({ page }, info) => {
  await mockApi(page, { hospitals: false });
  const map = await openMap(page);
  await expect(map.locator("path.map-state")).toHaveCount(51);
  await expect(stateShape(map, "CA")).toHaveClass(/fill-400/);

  await stateShape(map, "CA").click();
  const panel = map.locator(".map-panel");
  await expect(panel.getByText("The limits couldn't load")).toBeVisible();
  await expect(panel.getByText("Banner Health", { exact: true })).toBeVisible();
  await expect(panel.getByRole("link", { name: /Read the full policy/ })).toHaveCount(3); // links come from map_data.json
  await audit(page, `map limits failed ${info.project.name}`);
});

test("Spanish: state names, counts and the law come from the Spanish catalog", async ({ page }) => {
  await mockApi(page);
  const map = await openMap(page);
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await map.getByLabel("Elija un estado").selectOption({ label: "Nueva Jersey" });
  const panel = map.locator(".map-panel");
  await expect(panel.getByRole("heading", { name: "Nueva Jersey" })).toBeFocused();
  await expect(panel).toContainText(`${count(DATA.states.NJ.searchable)} hospitales que puede buscar`);
  await expect(panel).toContainText("Aún no leímos la política de ningún hospital aquí.");
  await expect(panel).toContainText("Solo información, no es asesoría legal.");
});
