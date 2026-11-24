import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import {
  BILL_AI_DOWN,
  BLURRY_BILL_READ,
  POLICY_AI_DOWN,
  SAMPLE_2_BILL_READ,
  SAMPLE_2_BILL_READ_LIVE,
  mockBaseApi,
} from "./fixtures";

// Rubric R3 (failure triggers), R1 (saved-results badge) and V3 (no dead ends), in English and Spanish.
// Needs the dev server started with NEXT_PUBLIC_DEMO_TRIGGERS=1 (playwright.config.ts sets it).

const T = {
  en: {
    cta: /check my bill/i,
    blurry: "Try a blurry photo",
    sample2: "Try sample 2",
    unreadable: "We couldn't read this photo clearly",
    looks: /The photo looks blurry/,
    retake: "Retake photo",
    byHand: "Enter details by hand",
    prefilled: "We filled in what we could read",
    upload: "Add your bill",
    readError: "We couldn't read your bill",
    busy: /Our reader is busy right now/,
    tryAgain: "Try again",
    simTitle: "Demo: the AI service is switched off",
    hospital: "Which hospital is this?",
    notListed: "My hospital isn't listed",
    findPolicy: "Next: find my hospital's policy",
    linkLabel: "Link to the policy",
    readLink: "Read this link",
    policyError: "We couldn't read that policy",
    limits: "Enter the limits yourself",
    limitsHospital: "Hospital name",
    savedBill: "Using saved results for speed (demo mode)",
    check: "Check what we found",
    dollarFor: /Go to Dollar For/,
    call: /Call the billing office/,
    allYouNeed: /No account\. No printer/,
    typeIt: "Type it in instead",
    limitsTitle: "Or enter the limits yourself",
  },
  es: {
    cta: /revisar mi factura/i,
    blurry: "Probar una foto borrosa",
    sample2: "Probar la muestra 2",
    unreadable: "No pudimos leer bien esta foto",
    looks: /borrosa/,
    retake: "Tomar otra foto",
    byHand: "Escribir los datos a mano",
    prefilled: "Llenamos lo que pudimos leer",
    upload: "Sube tu factura",
    readError: "No pudimos leer tu factura",
    busy: /Nuestro lector está ocupado/,
    tryAgain: "Intentar de nuevo",
    simTitle: "Demostración: el servicio de IA está apagado",
    hospital: "¿De qué hospital es?",
    notListed: "Mi hospital no está en la lista",
    findPolicy: "Siguiente: buscar la política de mi hospital",
    linkLabel: "Enlace a la política",
    readLink: "Leer este enlace",
    policyError: "No pudimos leer esa política",
    limits: "Escribir los límites tú",
    limitsHospital: "Nombre del hospital",
    savedBill: "Usamos resultados guardados para ir más rápido (modo de demostración)",
    check: "Revisa lo que encontramos",
    dollarFor: /Ir a Dollar For/,
    call: /Llama a la oficina de facturación/,
    allYouNeed: /No necesitas cuenta ni impresora/,
    typeIt: "Escribirla a mano",
    limitsTitle: "O escribe los límites tú",
  },
} as const;
type Lang = keyof typeof T;

async function audit(page: Page, label: string) {
  await page.waitForTimeout(700);
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, `${label}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
}

async function start(page: Page, lang: Lang, path = "/") {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(path);
  if (lang === "es") {
    await page.getByRole("combobox", { name: "Language" }).selectOption("es");
    await expect(page.locator("html")).toHaveAttribute("lang", "es");
  }
  await page.getByRole("button", { name: T[lang].cta }).click();
}

for (const lang of ["en", "es"] as const) {
  const t = T[lang];

  test(`R3 ${lang}: "Try a blurry photo" sends the real fixture and lands on the unreadable-photo screen`, async ({ page }) => {
    await mockBaseApi(page);
    let sent: Buffer | null = null;
    let url = "";
    await page.route("**/api/bill/read*", (route) => {
      url = route.request().url();
      sent = route.request().postDataBuffer();
      return route.fulfill({ json: BLURRY_BILL_READ });
    });
    await start(page, lang);
    await expect(page.getByText(lang === "en" ? "Demo tools" : "Herramientas de demostración")).toBeVisible();
    await page.getByRole("button", { name: t.blurry }).click();

    const banner = page.getByRole("alert").filter({ hasText: t.unreadable });
    await expect(banner).toBeVisible();
    await expect(banner).toContainText(t.looks);
    await expect(banner.getByRole("button", { name: t.retake })).toBeVisible();
    await expect(banner.getByRole("button", { name: t.byHand })).toBeVisible();
    // The real fixture went to the real endpoint: multipart upload named blurry-bill.jpg, and no simulation.
    expect(url).not.toContain("simulate=");
    expect(sent, "upload body").not.toBeNull();
    expect(String(sent).includes('filename="blurry-bill.jpg"')).toBe(true);
    expect((sent as unknown as Buffer).length).toBeGreaterThan(100_000);
    await audit(page, `unreadable photo ${lang.toUpperCase()}`);

    await banner.getByRole("button", { name: t.byHand }).click();
    // Pre-filled with what the reader did get.
    await expect(page.getByText(t.prefilled)).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Hospital", exact: true })).toHaveValue("ADENA HEALTH SYSTEM");
    await audit(page, `manual entry pre-filled ${lang.toUpperCase()}`);
  });

  test(`R3 ${lang}: Retake from the unreadable screen goes back to the upload step`, async ({ page }) => {
    await mockBaseApi(page);
    await page.route("**/api/bill/read*", (route) => route.fulfill({ json: BLURRY_BILL_READ }));
    await start(page, lang);
    await page.getByRole("button", { name: t.blurry }).click();
    await page.getByRole("button", { name: t.retake }).click();
    await expect(page.getByRole("button", { name: t.blurry })).toBeVisible();
  });

  test(`R3 ${lang}: ?simulate=ai_down reaches both readers and shows the real AI-unavailable screens`, async ({ page }) => {
    await mockBaseApi(page);
    const urls: string[] = [];
    await page.route("**/api/bill/read*", (route) => {
      urls.push(route.request().url());
      return route.fulfill({ status: 503, json: BILL_AI_DOWN });
    });
    await page.route("**/api/policy/read*", (route) => {
      urls.push(route.request().url());
      return route.fulfill({ status: 503, json: POLICY_AI_DOWN });
    });
    await start(page, lang, "/?simulate=ai_down");
    await expect(page.getByText(t.simTitle)).toBeVisible();

    await page.getByRole("button", { name: t.sample2 }).click();
    const billError = page.getByRole("alert").filter({ hasText: t.readError });
    await expect(billError).toContainText(t.busy);
    await expect(billError.getByRole("button", { name: t.tryAgain })).toBeVisible();
    await audit(page, `bill AI unavailable ${lang.toUpperCase()}`);

    // Retry runs the same path again (still simulated), then the patient types it in.
    await billError.getByRole("button", { name: t.tryAgain }).click();
    await expect(page.getByRole("alert").filter({ hasText: t.readError })).toBeVisible();
    await page.getByRole("button", { name: t.byHand }).click();
    await page.getByRole("textbox", { name: "Hospital", exact: true }).fill("Sample Lakes Hospital");
    await page.getByRole("combobox", { name: t.hospital }).click();
    await page.getByRole("option", { name: t.notListed }).click();
    await page.getByRole("button", { name: t.findPolicy }).click();

    await page.getByRole("textbox", { name: t.linkLabel }).fill("https://example.org/fap.pdf");
    await page.getByRole("button", { name: t.readLink }).click();
    const policyError = page.getByRole("alert").filter({ hasText: t.policyError });
    await expect(policyError).toContainText(t.busy);
    await expect(policyError.getByRole("button", { name: t.tryAgain })).toBeVisible();
    await audit(page, `policy AI unavailable ${lang.toUpperCase()}`);

    // Manual entry keeps what was already typed.
    await policyError.getByRole("button", { name: t.limits }).click();
    await expect(page.getByRole("textbox", { name: t.limitsHospital })).toHaveValue("Sample Lakes Hospital");

    expect(urls.length).toBeGreaterThanOrEqual(3);
    for (const u of urls) expect(u).toContain("simulate=ai_down");
  });

  test(`R1 ${lang}: the saved-results badge follows the API's source field`, async ({ page }) => {
    await mockBaseApi(page);
    let reply: object = SAMPLE_2_BILL_READ;
    await page.route("**/api/bill/read*", (route) => route.fulfill({ json: reply }));
    await start(page, lang);
    await page.getByRole("button", { name: t.sample2 }).click();
    await expect(page.getByRole("heading", { name: t.check })).toBeVisible();
    await expect(page.getByTestId("saved-results-badge")).toHaveText(t.savedBill);
    await audit(page, `saved-results badge ${lang.toUpperCase()}`);

    reply = SAMPLE_2_BILL_READ_LIVE;
    await page.goto("/");
    if (lang === "es") await page.getByRole("combobox", { name: "Language" }).selectOption("es");
    await page.getByRole("button", { name: t.cta }).click();
    await page.getByRole("button", { name: t.sample2 }).click();
    await expect(page.getByRole("heading", { name: t.check })).toBeVisible();
    await expect(page.getByTestId("saved-results-badge")).toHaveCount(0);
  });

  test(`V3 ${lang}: the not-listed path always offers a call, how to apply and Dollar For`, async ({ page }) => {
    await mockBaseApi(page, { liveMode: false });
    await start(page, lang);
    await expect(page.getByText(t.allYouNeed).first()).toBeVisible();
    await page.getByRole("button", { name: t.typeIt }).click();
    await page.getByRole("combobox", { name: t.hospital }).click();
    await page.getByRole("option", { name: t.notListed }).click();
    await page.getByRole("button", { name: t.findPolicy }).click();

    await expect(page.getByText(t.call)).toBeVisible();
    await expect(page.getByRole("link", { name: t.dollarFor })).toHaveAttribute("href", "https://dollarfor.org");
    await expect(page.getByRole("heading", { name: t.limitsTitle })).toBeVisible();
    await audit(page, `not listed ${lang.toUpperCase()}`);
  });
}
