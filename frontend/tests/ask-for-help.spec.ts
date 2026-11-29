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

const HELP_BUTTON = { name: "Ask someone to help me" } as const;

/** The whole page, as tests/accessibility.spec.ts audits it: no serious or critical violations. */
async function auditPage(page: Page, label: string) {
  await page.waitForTimeout(700);
  const results = await new AxeBuilder({ page }).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  const ids = results.violations.map((v) => `${v.id}:${v.impact ?? "unknown"}`).join(", ") || "none";
  console.log(`AXE ${label}: ${results.violations.length} total, ${serious.length} serious/critical (${ids})`);
  expect(serious, `${label}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
}

/** Open the home page, retrying the click until React has hydrated and the panel opens. */
async function openPanel(page: Page) {
  await page.goto("/");
  await expect(async () => {
    await page.getByRole("button", HELP_BUTTON).click({ timeout: 1000 });
    await expect(page.getByRole("heading", { name: "Ask someone to help you" })).toBeVisible({ timeout: 1000 });
  }).toPass({ timeout: 20_000 });
}

test("the button shows on the home page with helper mode off and hides with it on", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("button", HELP_BUTTON)).toBeVisible();
  const toggle = page.getByLabel("I'm helping someone else");
  await expect(async () => {
    await toggle.check({ timeout: 1000 });
    await expect(page.getByRole("button", HELP_BUTTON)).toHaveCount(0, { timeout: 1000 });
  }).toPass({ timeout: 20_000 });
  await toggle.uncheck();
  await expect(page.getByRole("button", HELP_BUTTON)).toBeVisible();
});

test("with a share sheet: Share hands it the message and the help link; closing the sheet is not an error", async ({ page, baseURL }) => {
  await page.addInitScript(() => {
    const calls: ShareData[] = [];
    Object.assign(window, { __shareCalls: calls, __shareCancel: false });
    Object.defineProperty(navigator, "share", {
      configurable: true,
      value: (data: ShareData) => {
        calls.push(data);
        const cancel = (window as unknown as { __shareCancel: boolean }).__shareCancel;
        return cancel ? Promise.reject(new DOMException("Share canceled", "AbortError")) : Promise.resolve();
      },
    });
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await openPanel(page);

  const link = `${new URL(baseURL ?? "").origin}/?helper=1`;
  const expected = `Can you help me look at a hospital bill? This free tool checks if I can get free or discounted care: ${link}`;
  await page.getByRole("button", { name: "Share…" }).click();
  const calls = () => page.evaluate(() => (window as unknown as { __shareCalls: ShareData[] }).__shareCalls);
  await expect.poll(async () => (await calls()).length).toBe(1);
  expect((await calls())[0]).toEqual({ title: "Can you help me with a hospital bill?", text: expected });

  // The person closes the share sheet: no message of any kind, and the panel stays as it was.
  await page.evaluate(() => Object.assign(window, { __shareCancel: true }));
  await page.getByRole("button", { name: "Share…" }).click();
  await expect.poll(async () => (await calls()).length).toBe(2);
  await expect(page.locator(".ask-help-panel").getByRole("alert")).toHaveCount(0);
  await expect(page.locator(".ask-help-panel").getByRole("status")).toHaveCount(0);
  await expect(page.getByLabel("Message to send")).toHaveValue(expected);
});

test("without a share sheet: Text, Email and Copy; Copy confirms and the clipboard has the message", async ({ page, context }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "share", { configurable: true, value: undefined });
  });
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await openPanel(page);

  const panel = page.locator(".ask-help-panel");
  await expect(panel.getByRole("button", { name: "Share…" })).toHaveCount(0);
  await expect(panel.getByRole("link", { name: "Send as a text" })).toBeVisible();
  await expect(panel.getByRole("link", { name: "Send as an email" })).toBeVisible();
  const message = await page.getByLabel("Message to send").inputValue();
  expect(await panel.getByRole("link", { name: "Send as a text" }).getAttribute("href")).toBe(
    `sms:?&body=${encodeURIComponent(message)}`,
  );
  expect(await panel.getByRole("link", { name: "Send as an email" }).getAttribute("href")).toBe(
    `mailto:?subject=${encodeURIComponent("Can you help me with a hospital bill?")}&body=${encodeURIComponent(message)}`,
  );

  await panel.getByRole("button", { name: "Copy message" }).click();
  await expect(panel.getByRole("status")).toContainText("Message copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(message);
});

test("a help link turns helper mode on and takes ?helper=1 out of the address bar", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?helper=1");
  await expect(page.getByLabel("I'm helping someone else")).toBeChecked();
  await expect(page.getByText("Navigator mode is on")).toBeVisible();
  await expect(page).toHaveURL((url) => url.pathname === "/" && url.search === "");

  // The toggle still works as usual afterwards, and a refresh starts with helper mode off.
  await page.getByLabel("I'm helping someone else").uncheck();
  await expect(page.getByText("Navigator mode is on")).toHaveCount(0);
  await page.getByLabel("I'm helping someone else").check();
  await expect(page.getByText("Navigator mode is on")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("button", HELP_BUTTON)).toBeVisible();
  await expect(page.getByLabel("I'm helping someone else")).not.toBeChecked();

  // Only the help-link parameter is removed.
  await page.goto("/?x=2&helper=1#how");
  await expect(page.getByLabel("I'm helping someone else")).toBeChecked();
  await expect(page).toHaveURL((url) => url.search === "?x=2" && url.hash === "#how");
});

test("390px, keyboard only: open, choose Spanish, copy, close; axe 0 on the home page with the options open", async ({ page, context }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "share", { configurable: true, value: undefined });
  });
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("button", HELP_BUTTON)).toBeVisible();

  const focused = () => page.evaluate(() => {
    const el = document.activeElement as HTMLElement | null;
    return el ? `${el.tagName.toLowerCase()}:${(el.getAttribute("aria-label") ?? el.innerText ?? "").trim() || (el as HTMLInputElement).value || ""}` : "";
  });
  /** Tab forward until the focused control matches; fails if it is never reached. */
  const tabTo = async (pattern: RegExp, max = 80) => {
    for (let i = 0; i < max; i += 1) {
      await page.keyboard.press("Tab");
      if (pattern.test(await focused())) return;
    }
    throw new Error(`Tab never reached ${pattern}; stopped on "${await focused()}"`);
  };

  // Enter on the button opens the options; retried until React has hydrated.
  await expect(async () => {
    await page.getByRole("button", HELP_BUTTON).focus({ timeout: 1000 });
    await page.keyboard.press("Enter");
    await expect(page.getByRole("heading", { name: "Ask someone to help you" })).toBeFocused({ timeout: 1000 });
  }).toPass({ timeout: 20_000 });

  // English is chosen; the arrow key moves to Español and focus stays on the choice.
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("English")).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(page.getByLabel("Español")).toBeChecked();
  await expect(page.getByLabel("Español")).toBeFocused();
  const message = page.getByLabel("Message to send");
  await expect(message).toHaveValue(/^¿Me ayudas a revisar una factura del hospital\? .+\/\?helper=1$/);

  await page.keyboard.press("Tab");
  await expect(message).toBeFocused();
  await tabTo(/^button:Copy message$/, 3);
  await page.keyboard.press("Enter");
  const panel = page.locator(".ask-help-panel");
  await expect(panel.getByRole("status")).toContainText("Message copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(await message.inputValue());
  // Copying leaves focus on the Copy button, so the next Tab goes on to the links.
  await expect(panel.getByRole("button", { name: "Copy message" })).toBeFocused();
  await tabTo(/^a:Send as a text$/, 2);
  await tabTo(/^a:Send as an email$/, 2);

  // Nothing is cut off or scrolls sideways at 390px, and every control is at least 44px tall.
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  for (const control of await panel.locator("button, a, label:has(input)").all()) {
    const box = await control.boundingBox();
    expect(box, "control is on screen").not.toBeNull();
    expect(box!.height).toBeGreaterThanOrEqual(44);
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(390);
  }
  await auditPage(page, "home 390px, ask-for-help options open");

  // Close with the keyboard: the button comes back and has focus.
  await tabTo(/^button:Close$/, 2);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", HELP_BUTTON)).toBeFocused();
});
