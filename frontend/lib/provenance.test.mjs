// Run: node --test frontend/lib/provenance.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { attachProvenance, provenanceOf, savedMessages } from "./provenance.ts";
import en from "../messages/en.json" with { type: "json" };
import es from "../messages/es.json" with { type: "json" };

test("reads source and cached from the API envelope (rubric R1)", () => {
  assert.deepEqual(provenanceOf({ success: true, data: {}, source: "cache", cached: ["sample_bill"] }), {
    source: "cache",
    cached: ["sample_bill"],
  });
  assert.deepEqual(provenanceOf({ success: true, data: {}, source: "live", cached: [] }), { source: "live", cached: [] });
});

test("an envelope without the fields, or with unknown values, has no provenance", () => {
  assert.equal(provenanceOf({ success: true, data: {} }), null);
  assert.equal(provenanceOf({ source: "maybe", cached: [] }), null);
  assert.equal(provenanceOf(null), null);
  assert.deepEqual(provenanceOf({ source: "cache", cached: ["sample_bill", "mystery", 3] }), {
    source: "cache",
    cached: ["sample_bill"],
  });
});

test("the badge shows only for cached answers, one message per saved kind", () => {
  assert.deepEqual(savedMessages({ source: "cache", cached: ["sample_bill"] }), ["saved.sample_bill"]);
  assert.deepEqual(savedMessages({ source: "cache", cached: ["saved_policy"] }), ["saved.saved_policy"]);
  assert.deepEqual(savedMessages({ source: "live", cached: [] }), []);
  assert.deepEqual(savedMessages(null), []);
  assert.deepEqual(savedMessages(undefined), []);
});

test("provenance is added to a copy of the data, never to the original", () => {
  const data = { status: "likely_free" };
  const out = attachProvenance(data, { source: "cache", cached: ["saved_policy"] });
  assert.deepEqual(out, { status: "likely_free", provenance: { source: "cache", cached: ["saved_policy"] } });
  assert.equal("provenance" in data, false);
  assert.deepEqual(attachProvenance([1, 2], { source: "cache", cached: ["saved_policy"] }), [1, 2]);
  assert.equal(attachProvenance(data, null), data);
});

test("badge text exists in English and Spanish", () => {
  for (const key of ["saved.sample_bill", "saved.saved_policy"]) {
    assert.ok(en[key], `en ${key}`);
    assert.ok(es[key], `es ${key}`);
  }
});
