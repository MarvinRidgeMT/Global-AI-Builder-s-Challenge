// Run: node --test frontend/lib/helperVoice.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { HELPER_PREFIX, helperKeyFor } from "./helperVoice.ts";

const read = (name) => JSON.parse(readFileSync(new URL(`../messages/${name}.json`, import.meta.url), "utf8"));
const en = read("en");
const es = read("es");
const has = (catalog) => (k) => Object.hasOwn(catalog, k);

test("helper mode uses the helper wording when the language has it", () => {
  assert.equal(helperKeyFor("questions.household", has(en), has(en)), "helper.questions.household");
  assert.equal(helperKeyFor("questions.household", has(es), has(en)), "helper.questions.household");
});

test("keys without a helper version are unchanged", () => {
  assert.equal(helperKeyFor("upload.choose", has(en), has(en)), "upload.choose");
});

test("a preview language with only the patient wording keeps it; one with neither falls back to English helper wording", () => {
  const preview = { "questions.household": "Số người trong hộ của bạn" };
  assert.equal(helperKeyFor("questions.household", has(preview), has(en)), "questions.household");
  assert.equal(helperKeyFor("evidence.result.title", has({}), has(en)), "helper.evidence.result.title");
});

test("every helper key replaces a real key, keeps its {placeholders}, and talks about them, not you", () => {
  const helperKeys = Object.keys(en).filter((k) => k.startsWith(HELPER_PREFIX));
  assert.ok(helperKeys.length >= 30, `only ${helperKeys.length} helper keys`);
  const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  for (const k of helperKeys) {
    const base = k.slice(HELPER_PREFIX.length);
    assert.ok(Object.hasOwn(en, base), `${k} has no base key`);
    assert.deepEqual(vars(en[k]), vars(en[base]), `${k} placeholders (en)`);
    assert.deepEqual(vars(es[k]), vars(es[base]), `${k} placeholders (es)`);
    assert.ok(!/\byour\b/i.test(en[k]), `${k} still says "your"`);
  }
});

test("the step-3 and result wording from the Sparkathon review says their", () => {
  assert.equal(en["helper.questions.household"], "People in their household");
  for (const k of ["evidence.bill.title", "evidence.household.title", "wow.deadline.title", "evidence.result.title"]) {
    assert.match(en[`helper.${k}`], /^Their /);
  }
});
