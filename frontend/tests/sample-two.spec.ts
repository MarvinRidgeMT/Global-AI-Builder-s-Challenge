import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type APIRequestContext } from "@playwright/test";
import { MARSHFIELD_ELIGIBILITY, SAMPLE_2_BILL_READ, mockBaseApi } from "./fixtures";

// Rubric R2: a second ordinary example, end to end in Spanish. Sample 2 = Marshfield Clinic (WI), household of 4,
// $99,000 a year (eval/data/households.json E2E-04) -> 300% of the poverty line -> "Likely a discount" (75% off).
// Sample 1 is Fort HealthCare, so this is a different hospital AND a different household.
//
// The UI runs on mocks copied from the real backend (tests/fixtures.ts). The packet PDF is NOT mocked when a
// backend is up: start one with
//   DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1 .venv/bin/uvicorn backend.app:app --port 8000
// (or set BACKEND_URL, which also points the dev server's /api proxy there). Without it, the PDF check is skipped.

const BACKEND = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const PYTHON = path.resolve(__dirname, "..", "..", ".venv", "bin", "python");

async function backendUp(request: APIRequestContext): Promise<boolean> {
  try {
    const res = await request.get(`${BACKEND}/api/health`, { timeout: 2_000 });
    return res.ok();
  } catch {
    return false;
  }
}

/** Text of a PDF, read by pdfplumber (the backend's own dependency). Null when the venv isn't there. */
function pdfText(file: string): string | null {
  if (!existsSync(PYTHON)) return null;
  const script = "import sys, pdfplumber\nwith pdfplumber.open(sys.argv[1]) as p:\n    print('\\n'.join(pg.extract_text() or '' for pg in p.pages))";
  return execFileSync(PYTHON, ["-I", "-c", script, file], { encoding: "utf8" });
}

test("R2: sample 2 runs end to end in Spanish and ends in 'Likely a discount' with a Spanish packet", async ({ page, request }, info) => {
  const live = await backendUp(request);
  await mockBaseApi(page);
  await page.route("**/api/bill/read*", (route) => route.fulfill({ json: SAMPLE_2_BILL_READ }));
  if (!live) {
    await page.route("**/api/packet", (route) =>
      route.fulfill({ status: 200, contentType: "application/pdf", body: "%PDF-1.4\n%%EOF" }),
    );
  }

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await page.getByRole("button", { name: /revisar mi factura/i }).click();
  await page.getByRole("button", { name: "Probar la muestra 2" }).click();

  await expect(page.getByRole("heading", { name: "Revisa lo que encontramos" })).toBeVisible();
  await expect(page.getByText("MC-55203917")).toBeVisible();
  // The hospital the backend matched from the bill (not sample 1's Fort HealthCare).
  await expect(page.getByRole("strong").filter({ hasText: "Marshfield Clinic Health System" })).toBeVisible();
  await page.getByRole("button", { name: "Todo está bien" }).click();

  await expect(page.getByRole("heading", { name: "Dos preguntas rápidas" })).toBeVisible();
  await page.getByRole("textbox", { name: "Personas en tu hogar" }).fill("4");
  await page.getByLabel("Ingreso anual del hogar, antes de impuestos").fill("99,000");
  await page.getByRole("button", { name: "Ver mi resultado" }).click();

  await expect(page.getByRole("heading", { name: "Probablemente un descuento" })).toBeVisible();
  await expect(page.getByText(/300\s?%/).first()).toBeVisible();
  await page.waitForTimeout(700);
  const axe = await new AxeBuilder({ page }).analyze();
  const serious = axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  console.log(`AXE sample 2 result ES: ${axe.violations.length} total, ${serious.length} serious/critical`);
  expect(serious).toEqual([]);

  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Obtener mi solicitud" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("BillBack-application-marshfield-clinic-health-system.pdf");
  await expect(page.getByText("Tu solicitud está lista")).toBeVisible();

  if (!live) {
    info.annotations.push({ type: "skip-pdf", description: `No backend at ${BACKEND}: the packet PDF text was not checked.` });
    test.skip(true, `PDF text check skipped: start the backend (DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1) at ${BACKEND}`);
    return;
  }
  const file = info.outputPath("packet.pdf");
  await download.saveAs(file);
  const text = pdfText(file);
  if (text === null) {
    test.skip(true, `PDF text check skipped: no Python venv at ${PYTHON}`);
    return;
  }
  expect(text).toContain("MC-55203917");
  expect(text).toContain("Solicitud de asistencia financiera");
  expect(text).toContain("MARSHFIELD CLINIC HEALTH SYSTEM");
});

test("R2: the fixtures match what the real backend says for sample 2", async ({ request }) => {
  test.skip(!(await backendUp(request)), `No backend at ${BACKEND}`);
  const res = await request.post(`${BACKEND}/api/eligibility`, {
    data: { hospital_slug: "marshfield-clinic-health-system", household_size: 4, annual_income: 99000, state: "WI" },
  });
  const body = await res.json();
  expect(body.data.status).toBe(MARSHFIELD_ELIGIBILITY.data.status);
  expect(body.data.percent_of_fpl).toBe(MARSHFIELD_ELIGIBILITY.data.percent_of_fpl);
  expect(body.data.tier.value).toBe(MARSHFIELD_ELIGIBILITY.data.tier.value);
  expect(body.source).toBe("cache");
});
