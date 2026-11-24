// Run: node --test frontend/lib/triage.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { ACTIONS, applyAccount, applyAmount, foundPlan, parseTriage } from "./triage.ts";
import en from "../messages/en.json" with { type: "json" };
import es from "../messages/es.json" with { type: "json" };

const FIELD = (value, confidence = 0.95, normalized = null) => ({ value, confidence, note: "", normalized });
const DATA = {
  fields: {
    hospital_name: FIELD("USA Health"),
    hospital_address: FIELD("1200 Magnolia Grove Blvd, Mobile, AL 36617"),
    amount_due: FIELD("$2,590.00", 0.9, 259000),
    service_date: FIELD(null, 0),
    account_number: FIELD(null, 0),
  },
  fields_to_confirm: ["service_date", "account_number"],
  weak_fields: ["service_date", "account_number"],
};

test("missing or broken triage is an ordinary bill", () => {
  for (const raw of [undefined, null, "x", {}, { action: "explode" }]) {
    assert.equal(parseTriage(raw).action, "continue");
  }
});

test("parse keeps only known shapes", () => {
  const t = parseTriage({ action: "add_page", holds_values: true, doc_type: "hospital_bill",
    params: { missing_pages: [1, "x"], total_pages: 2 }, notes: ["rotated", 4], confirm: ["amount_due"] });
  assert.deepEqual(t.params.missing_pages, [1]);
  assert.deepEqual(t.notes, ["rotated"]);
});

test("every action has a plan with copy in English and Spanish", () => {
  for (const action of ACTIONS) {
    const plan = foundPlan(parseTriage({ action, params: { missing_pages: [1], total_pages: 2, accounts: [] } }));
    if (action === "continue" || action === "unreadable") {
      assert.equal(plan, null, action);
      continue;
    }
    assert.ok(plan.buttons.length >= 2, `${action} offers at least two ways forward`);
    for (const key of [plan.title, plan.body, plan.next, ...plan.buttons.map((b) => `found.btn.${b}`)]) {
      assert.ok(en[key], `en ${key}`);
      assert.ok(es[key], `es ${key}`);
    }
  }
});

test("routing screens always let the patient go on", () => {
  for (const action of ["not_medical", "insurance_eob"]) {
    assert.ok(foundPlan(parseTriage({ action })).buttons.includes("continue_anyway"), action);
  }
  assert.equal(foundPlan(parseTriage({ action: "collections_letter" })).buttons[0], "continue");
});

test("every screen keeps a way to type the details, so nothing read is lost", () => {
  for (const action of ACTIONS) {
    const plan = foundPlan(parseTriage({ action }));
    if (plan && action !== "request_itemized") assert.ok(plan.buttons.includes("manual"), action);
  }
});

test("notes have copy", () => {
  for (const note of ["rotated", "itemized_line", "other_language", "doc_type_unsure"]) {
    assert.ok(en[`found.note.${note}`] && es[`found.note.${note}`], note);
  }
});

test("picking an account fills its number, date and balance and keeps everything else", () => {
  const picked = applyAccount(DATA, { account_number: "UH-4523390", service_date: "06/19/2026", amount: "$1,120.00", amount_cents: 112000 });
  assert.equal(picked.fields.account_number.value, "UH-4523390");
  assert.equal(picked.fields.amount_due.normalized, 112000);
  assert.equal(picked.fields.hospital_name.value, "USA Health");
  assert.ok(picked.fields_to_confirm.includes("amount_due"));
  assert.equal(DATA.fields.account_number.value, null, "the original read is not changed");
});

test("choosing an amount sets it and still asks the patient to look", () => {
  const chosen = applyAmount(DATA, 66900, "$669.00");
  assert.equal(chosen.fields.amount_due.normalized, 66900);
  assert.ok(chosen.fields_to_confirm.includes("amount_due"));
  assert.equal(DATA.fields.amount_due.normalized, 259000);
});
