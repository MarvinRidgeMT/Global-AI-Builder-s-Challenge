// Run: node --test frontend/lib/navigatorsFacts.test.mjs
// The /navigators page hard-codes a few accuracy numbers; this fails as soon as docs/RESULTS.md says otherwise.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { ACCURACY, BATCH_ROUTE, FEEDBACK_EMAIL } from "./navigatorsFacts.ts";

const results = readFileSync(new URL("../../docs/RESULTS.md", import.meta.url), "utf8");

function summaryRow(label) {
  const line = results.split("\n").find((l) => l.startsWith(`| ${label} |`));
  assert.ok(line, `docs/RESULTS.md has no summary row "${label}"`);
  return line.split("|")[2].trim();
}

for (const fact of ACCURACY) {
  test(`${fact.key} matches docs/RESULTS.md`, () => {
    const cell = summaryRow(fact.resultsRow);
    assert.ok(cell === fact.value || cell.startsWith(`${fact.value} `), `RESULTS says "${cell}", page says "${fact.value}"`);
  });
}

test("links are either unset or well-formed", () => {
  assert.ok(BATCH_ROUTE === null || BATCH_ROUTE.startsWith("/"));
  assert.ok(FEEDBACK_EMAIL === null || /^[^@\s]+@[^@\s]+\.[a-z]+$/i.test(FEEDBACK_EMAIL));
});
