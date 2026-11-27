import { expect, test, type Page } from "@playwright/test";

// S3: the security headers are on every page, and the real flow (sample bill -> result -> application PDF,
// read-aloud, policy receipt, /states) runs with zero Content-Security-Policy violations.
// Runs against the real backend (start it with BILL_CACHE_ONLY=1 DEMO_CACHE_ONLY=1 so the sample bill and policy
// come from the cache: no model calls). Works on `next dev` (PR #2's config) and on a production build.

const READ_ALOUD = "Read it to me";

const REQUIRED_CSP = [
  "default-src 'self'",
  "img-src 'self' data: blob:",
  "connect-src 'self'",
  "frame-ancestors 'none'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
];

async function watchCsp(page: Page): Promise<string[]> {
  const violations: string[] = [];
  page.on("console", (msg) => {
    if (/Content Security Policy|Content-Security-Policy/i.test(msg.text())) violations.push(msg.text());
  });
  await page.exposeFunction("__reportCsp", (text: string) => violations.push(text));
  await page.addInitScript(() => {
    document.addEventListener("securitypolicyviolation", (event) => {
      const report = (window as unknown as { __reportCsp: (t: string) => void }).__reportCsp;
      report(`${event.violatedDirective} blocked ${event.blockedURI || "inline"}`);
    });
  });
  return violations;
}

test("the home page sends the security headers and a per-request script nonce", async ({ request }) => {
  const first = await request.get("/");
  const second = await request.get("/");
  const headers = first.headers();
  const csp = headers["content-security-policy"] ?? "";
  for (const directive of REQUIRED_CSP) expect(csp).toContain(directive);
  expect(csp).toMatch(/script-src 'self' 'nonce-[A-Za-z0-9+/=]+' 'strict-dynamic'/);
  // `next dev` needs eval for React's error overlay; a production build must never send it.
  // Production check: `npm run build && npm start -- -p 3002`, then `PW_PRODUCTION=1 npm run test:security`.
  if (process.env.PW_PRODUCTION === "1") expect(csp).not.toContain("'unsafe-eval'");
  expect(csp).not.toMatch(/script-src[^;]*'unsafe-inline'/);
  const nonce = (h: string) => /'nonce-([^']+)'/.exec(h)?.[1];
  expect(nonce(csp)).not.toEqual(nonce(second.headers()["content-security-policy"] ?? ""));
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["referrer-policy"]).toBe("no-referrer");
  expect(headers["permissions-policy"]).toBe("camera=(self), microphone=(), geolocation=()");
  expect(headers["cross-origin-opener-policy"]).toBe("same-origin");
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["x-powered-by"]).toBeUndefined();
  // Every script tag carries this request's nonce.
  const html = await first.text();
  const scripts = html.match(/<script\b[^>]*>/g) ?? [];
  expect(scripts.length).toBeGreaterThan(0);
  for (const tag of scripts) expect(tag).toContain(`nonce="${nonce(csp)}"`);
});

test("the API sends its own locked-down headers", async ({ request }) => {
  const res = await request.get("/api/health");
  expect(res.ok()).toBe(true);
  const headers = res.headers();
  expect(headers["content-security-policy"]).toBe("default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["referrer-policy"]).toBe("no-referrer");
  expect(headers["cross-origin-opener-policy"]).toBe("same-origin");
});

test("sample bill -> result -> application PDF -> read-aloud runs with zero CSP violations", async ({ page }, info) => {
  // The CSP doesn't depend on the viewport; the 390px flow is covered by accessibility.spec.ts.
  test.skip(info.project.name !== "desktop", "CSP check runs once, on desktop");
  const violations = await watchCsp(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: /check my bill/i }).click();
  await page.getByRole("button", { name: "Try a sample bill" }).click();
  await expect(page.getByRole("heading", { name: "Check what we found" })).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "It's right" }).click();
  await page.getByRole("button", { name: "Looks right" }).click();
  await expect(page.getByRole("heading", { name: "Two quick questions" })).toBeVisible();
  await page.getByLabel("Yearly household income, before taxes").fill("18000");
  await page.getByRole("button", { name: "See my result" }).click();
  await expect(page.getByRole("button", { name: "Get my application" })).toBeVisible({ timeout: 30_000 });
  // The policy receipt: the real policy page as a data: image from /api/policy/page (img-src data:).
  await page.getByRole("button", { name: "See it in the hospital's policy" }).click();
  await expect(page.locator('img[src^="data:image/png"]').first()).toBeVisible({ timeout: 30_000 });

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Get my application" }).click();
  const saved = await download;
  expect(saved.suggestedFilename()).toMatch(/\.pdf$/);
  // The saved file is the real PDF from /api/packet (fetched, then saved from a blob: link).
  const path = await saved.path();
  const { readFile } = await import("node:fs/promises");
  const bytes = await readFile(path);
  expect(bytes.subarray(0, 5).toString("latin1")).toBe("%PDF-");
  expect(bytes.length).toBeGreaterThan(2_000);
  // The PDF is saved as a file, never shown inside the page (frame-src / object-src 'none' can't break it), so the
  // API's own headers (default-src 'none', DENY) never reach a viewer: a saved file has no HTTP headers.
  await expect(page.locator("iframe, object, embed")).toHaveCount(0);

  await page.getByRole("button", { name: READ_ALOUD }).click();
  await page.waitForTimeout(500);
  expect(violations).toEqual([]);
});

test("the watcher sees a violation: an off-site image is blocked", async ({ page }) => {
  // Proves the zero-violation checks can fail: the CSP blocks other origins and the watcher hears about it.
  const violations = await watchCsp(page);
  await page.goto("/");
  await page.evaluate(() => {
    const img = document.createElement("img");
    img.src = "https://example.com/tracker.png";
    document.body.appendChild(img);
  });
  await expect.poll(() => violations.join("\n")).toContain("img-src");
});

test("/states renders every message with zero CSP violations", async ({ page }) => {
  const violations = await watchCsp(page);
  await page.goto("/states");
  await page.waitForLoadState("networkidle");
  expect(violations).toEqual([]);
});
