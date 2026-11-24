// Run: node --test frontend/lib/handCheck.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { findHandCheck, handCheckMessage, sameUrl } from "./handCheck.ts";
import en from "../messages/en.json" with { type: "json" };
import es from "../messages/es.json" with { type: "json" };

const DATA = {
  source: "eval/results/live_mode_check.csv",
  policies: {
    "http://example.org/fap.pdf": { hospital: "Example", fields: 5, checked: 0, reader_right: 0 },
    "https://other.org/policy/": { hospital: "Other", fields: 5, checked: 5, reader_right: 4 },
    "https://third.org/p.pdf": { hospital: "Third", fields: 5, checked: 2, reader_right: 2 },
  },
};

test("URLs match regardless of http/https, case of the host and a trailing slash", () => {
  assert.equal(sameUrl("https://EXAMPLE.org/fap.pdf", "http://example.org/fap.pdf"), true);
  assert.equal(sameUrl("https://other.org/policy", "https://other.org/policy/"), true);
  assert.equal(sameUrl("https://other.org/policy?a=1", "https://other.org/policy"), false);
  assert.equal(sameUrl("not a url", "https://other.org"), false);
});

test("finds the entry for a pasted link, or nothing", () => {
  assert.equal(findHandCheck(DATA, "https://example.org/fap.pdf")?.hospital, "Example");
  assert.equal(findHandCheck(DATA, "https://unknown.org/x.pdf"), null);
  assert.equal(findHandCheck(DATA, null), null);
  assert.equal(findHandCheck(null, "https://example.org/fap.pdf"), null);
  assert.equal(findHandCheck({ policies: "nope" }, "https://example.org/fap.pdf"), null);
});

test("nothing checked says 'not yet checked', never a number", () => {
  assert.deepEqual(handCheckMessage(DATA.policies["http://example.org/fap.pdf"]), { key: "live.hand_check_none", vars: {} });
});

test("fully checked shows right/total; partly checked says how many were checked", () => {
  assert.deepEqual(handCheckMessage(DATA.policies["https://other.org/policy/"]), {
    key: "live.hand_check_all",
    vars: { right: 4, total: 5 },
  });
  assert.deepEqual(handCheckMessage(DATA.policies["https://third.org/p.pdf"]), {
    key: "live.hand_check_some",
    vars: { right: 2, checked: 2, total: 5 },
  });
});

test("bad numbers are treated as not checked", () => {
  assert.equal(handCheckMessage({ hospital: "", fields: 5, checked: "3", reader_right: 3 }).key, "live.hand_check_none");
  assert.equal(handCheckMessage({ hospital: "", fields: 5, checked: 2, reader_right: 3 }).key, "live.hand_check_none");
});

test("chip text exists in English and Spanish", () => {
  for (const key of ["live.hand_check_none", "live.hand_check_all", "live.hand_check_some"]) {
    assert.ok(en[key] && es[key], key);
  }
});
