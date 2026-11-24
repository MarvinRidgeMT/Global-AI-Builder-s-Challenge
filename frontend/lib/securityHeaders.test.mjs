// Run: node --test frontend/lib/securityHeaders.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { contentSecurityPolicy, staticSecurityHeaders } from "./securityHeaders.ts";

const directives = (csp) => csp.split("; ");

test("production adds upgrade-insecure-requests; local and preview don't", () => {
  assert.ok(directives(contentSecurityPolicy("n", false, true)).includes("upgrade-insecure-requests"));
  assert.ok(!contentSecurityPolicy("n", false, false).includes("upgrade-insecure-requests"));
  assert.ok(!contentSecurityPolicy("n", false).includes("upgrade-insecure-requests"));
});

test("eval only in development; the nonce is in script-src", () => {
  assert.ok(!contentSecurityPolicy("abc", false, true).includes("'unsafe-eval'"));
  assert.ok(contentSecurityPolicy("abc", true).includes("'unsafe-eval'"));
  assert.ok(directives(contentSecurityPolicy("abc", false)).includes("script-src 'self' 'nonce-abc' 'strict-dynamic'"));
});

test("nothing can be framed or embedded", () => {
  const d = directives(contentSecurityPolicy("n", false, true));
  for (const rule of ["frame-src 'none'", "frame-ancestors 'none'", "object-src 'none'", "default-src 'self'"]) {
    assert.ok(d.includes(rule), rule);
  }
});

test("HSTS only on the production deployment", () => {
  const has = (prod) => staticSecurityHeaders(prod).some((h) => h.key === "Strict-Transport-Security");
  assert.equal(has(true), true);
  assert.equal(has(false), false);
});
