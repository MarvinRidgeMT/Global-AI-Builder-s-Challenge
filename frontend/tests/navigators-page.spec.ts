import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { ACCURACY } from "../lib/navigatorsFacts";

async function audit(page: Page, label: string) {
  await page.waitForTimeout(400);
  const results = await new AxeBuilder({ page }).analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total (${ids})`);
  expect(results.violations, label).toEqual([]);
}

test("/navigators reads in EN and ES, passes axe, works by keyboard and prints without the controls", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/navigators");
  await expect(page).toHaveTitle("BillBack for caseworkers and clinics");
  await expect(page.getByRole("heading", { level: 1, name: "BillBack for caseworkers and clinics" })).toBeVisible();
  for (const name of ["What BillBack does", "What it doesn't do", "Using it with several clients", "What to bring",
    "Languages", "Accuracy and limits", "Where to get human help", "Tell us what would make this useful"]) {
    await expect(page.getByRole("heading", { level: 2, name })).toBeVisible();
  }
  for (const fact of ACCURACY) await expect(page.getByText(fact.value, { exact: false }).first()).toBeVisible();
  await expect(page.getByText("Likely eligible — not a guarantee.").first()).toBeVisible();
  await expect(page.getByText("Batch mode (several bills at once): turn on “I'm helping someone else”, then choose “Check several bills at once” on the upload screen.")).toBeVisible();
  await expect(page.getByText("A feedback address is coming soon.")).toBeVisible();
  await expect(page.getByRole("link", { name: /Go to Dollar For/ })).toHaveAttribute("href", "https://dollarfor.org");
  await audit(page, "/navigators EN");

  // Keyboard: the first Tab stops land on real controls with a visible focus ring.
  await page.keyboard.press("Tab");
  await expect(page.locator(":focus-visible")).toBeVisible();
  await page.getByRole("button", { name: "Print this page" }).focus();
  await expect(page.getByRole("button", { name: "Print this page" })).toBeFocused();

  await page.getByRole("combobox", { name: "Language" }).selectOption("es");
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await expect(page).toHaveTitle("BillBack para trabajadores sociales y clínicas");
  await expect(page.getByRole("heading", { level: 1, name: "BillBack para trabajadores sociales y clínicas" })).toBeVisible();
  await expect(page.getByText("Probablemente califica", { exact: false }).first()).toBeVisible();
  await audit(page, "/navigators ES");

  await page.getByRole("combobox", { name: "Idioma" }).selectOption("en");
  await page.emulateMedia({ media: "print", reducedMotion: "reduce" });
  await expect(page.getByRole("button", { name: "Print this page" })).toBeHidden();
  await expect(page.locator(".navigators-nav")).toBeHidden();
  await expect(page.getByText("(dollarfor.org)")).toBeVisible();
});

test("the footer links to /navigators", async ({ page }) => {
  await page.route("**/api/**", (r) => r.fulfill({ json: { success: true, data: [], error: null } }));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("link", { name: "For caseworkers and clinics" }).click();
  await expect(page).toHaveURL(/\/navigators$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("BillBack for caseworkers and clinics");
});
