import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

async function audit(page: Page, label: string) {
  await page.waitForTimeout(400);
  const results = await new AxeBuilder({ page }).include(".ask-help-panel").analyze();
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total (${ids})`);
  expect(results.violations, label).toEqual([]);
}

test("Ask someone to help me: a ready EN/ES message whose link opens BillBack in helper mode", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Ask someone to help me" }).click();

  const panelTitle = page.getByRole("heading", { name: "Ask someone to help you" });
  await expect(panelTitle).toBeFocused();
  const message = page.getByLabel("Message to send");
  await expect(message).toHaveValue(/^Can you help me look at a hospital bill\? .+\/\?helper=1$/);
  await expect(page.getByRole("link", { name: "Send as a text" })).toHaveAttribute("href", /^sms:\?&body=Can%20you%20help/);
  await expect(page.getByRole("link", { name: "Send as an email" })).toHaveAttribute("href", /^mailto:\?subject=/);
  await audit(page, "ask-for-help EN");

  await page.getByLabel("Español").check();
  await expect(message).toHaveValue(/^¿Me ayudas a revisar una factura del hospital\? .+\/\?helper=1$/);
  await expect(message).toHaveAttribute("lang", "es");

  // The link: the app opens with "I'm helping someone else" on, talks about "them", and hides the button.
  const link = (await message.inputValue()).split(" ").pop() ?? "";
  await page.goto(new URL(link).pathname + new URL(link).search);
  await expect(page.getByLabel("I'm helping someone else")).toBeChecked();
  await expect(page.getByText("Navigator mode is on")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("THEY MAY NOT");
  await expect(page.getByRole("button", { name: "Ask someone to help me" })).toHaveCount(0);

  // Turning helper mode off brings the patient's wording and the button back.
  await page.getByLabel("I'm helping someone else").uncheck();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("YOU MAY NOT");
  await expect(page.getByRole("button", { name: "Ask someone to help me" })).toHaveCount(1);
});
