// Run: node --test frontend/lib/decisionRecord.test.mjs   (Node 23.6+ strips the TypeScript types)
import assert from "node:assert/strict";
import test from "node:test";
import { buildDecisionRecord, isDecision, last4, recordFilename, RECORD_SCHEMA } from "./decisionRecord.ts";

const DECISION = {
  schema: "billback.decision/1",
  decided_at: "2026-11-24T05:00:00+00:00",
  status: "likely_free",
  rule: { kind: "income_limit", tier_id: "free", tier_type: "free", op: "<=", threshold_percent: 200,
    percent_of_fpl: 165.4, percent_text: "165%", text: "165% ≤ 200% → likely free" },
  tiers_checked: [],
  inputs: { household_size: 3, annual_income: 45000, state: "WI" },
  policy: { slug: "marshfield-clinic-health-system", hospital_name: "Marshfield Clinic Health System",
    source_url: "https://example.org/fap.pdf", retrieved_at: "2026-11-22", sha256: "e".repeat(64),
    sha256_short: "e".repeat(12), rules_sha256: "3".repeat(64), page_count: 9, rules: { hospital_name: "x" } },
  versions: { engine_version: "a6263851e832", engine_source_sha256: "5".repeat(64), rules_schema_version: "1.0",
    reader_model: null, fpl_year: 2026, fpl_source_url: null, fpl_table_sha256: "b".repeat(64) },
};
const BILL = {
  fields: {
    hospital_name: "Lakeside Pretend Medical Center",
    hospital_address: "1 Main St, Marshfield, WI 54449",
    amount_due: "$4,812.00",
    service_date: "03/14/2026",
    account_number: "LPMC-0048-213",
  },
  hospital: { slug: "marshfield-clinic-health-system", name: "Marshfield Clinic", state: "WI" },
};
const NOW = new Date("2026-11-24T12:00:00Z");

test("account number is cut to its last 4 letters or digits", () => {
  assert.equal(last4("LPMC-0048-213"), "8213");
  assert.equal(last4(" 12 "), "12");
  assert.equal(last4(""), null);
  assert.equal(last4(null), null);
});

test("the record keeps the confirmed answers and never the full account number or the address", () => {
  const record = buildDecisionRecord({ decision: DECISION, bill: BILL, household: 3, income: 45000, state: "WI", now: NOW });
  const text = JSON.stringify(record);
  assert.equal(record.schema, RECORD_SCHEMA);
  assert.equal(record.created_at, "2026-11-24T12:00:00.000Z");
  assert.deepEqual(record.inputs, {
    household_size: 3, annual_income: 45000, state: "WI", confirmed_by: "patient",
    bill: { hospital_name: "Lakeside Pretend Medical Center", amount_due: "$4,812.00", service_date: "03/14/2026",
      account_number_last4: "8213" },
  });
  assert.ok(!text.includes("0048"), "full account number leaked");
  assert.ok(!text.includes("1 Main St"), "address leaked");
  assert.equal(record.decision, DECISION);
  assert.match(record.how_to_verify, /scripts\/verify_decision\.py/);
});

test("only a real decision object is accepted", () => {
  assert.equal(isDecision(DECISION), true);
  assert.equal(isDecision(null), false);
  assert.equal(isDecision({ ...DECISION, schema: "other" }), false);
  assert.equal(isDecision({ ...DECISION, rule: undefined }), false);
});

test("file name is safe and dated", () => {
  assert.equal(recordFilename("marshfield-clinic-health-system", NOW),
    "BillBack-decision-record-marshfield-clinic-health-system-2026-11-24.json");
  assert.equal(recordFilename("../../etc", NOW), "BillBack-decision-record-etc-2026-11-24.json");
});
