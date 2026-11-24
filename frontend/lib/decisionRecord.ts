// Decision record (S2): a JSON file the browser builds from the result it already has. Nothing is sent or saved.
// Anyone can replay it with `python scripts/verify_decision.py <file>` and get MATCH or MISMATCH.

import type { MessageKey, Translate } from "./i18n";
import type { ConfirmedBill, Decision, DecisionRule, EligibilityStatus } from "./types";

const OPS: Record<NonNullable<DecisionRule["op"]>, string> = { "<=": "≤", "<": "<", ">": ">", ">=": "≥" };

/** The coded rule in the reader's language, e.g. "146% ≤ 200% → likely free". */
export function ruleSentence(rule: DecisionRule, status: EligibilityStatus, t: Translate): string {
  const word = t(`decision.word.${status}` as MessageKey);
  if (rule.kind === "income_table") return t("decision.rule.income_table", { word });
  if (rule.threshold_percent === null || rule.op === null) return t("decision.rule.unresolved_none", { word });
  const vars = { pct: rule.percent_text, op: OPS[rule.op], thr: `${rule.threshold_percent}%`, word };
  return t(`decision.rule.${rule.kind}` as MessageKey, vars);
}

export const RECORD_SCHEMA = "billback.decision-record/1";
export const VERIFY_COMMAND = "python scripts/verify_decision.py";

export interface DecisionRecord {
  schema: typeof RECORD_SCHEMA;
  created_at: string;
  note: string;
  /** What the patient confirmed on screen. The account number is cut to its last 4 characters. */
  inputs: {
    household_size: number;
    annual_income: number;
    state: string;
    confirmed_by: "patient";
    bill: {
      hospital_name: string;
      amount_due: string;
      service_date: string;
      account_number_last4: string | null;
    };
  };
  how_to_verify: string;
  /** From the server: the rule that fired, the rules used, versions and hashes. */
  decision: Decision;
}

/** Last 4 letters/digits of an account number, or null. Spaces and dashes don't count. */
export function last4(account: string | null | undefined): string | null {
  const clean = (account ?? "").replace(/[^0-9A-Za-z]/g, "");
  return clean ? clean.slice(-4) : null;
}

export function isDecision(value: unknown): value is Decision {
  if (!value || typeof value !== "object") return false;
  const d = value as Partial<Decision>;
  return (
    d.schema === "billback.decision/1" &&
    !!d.rule &&
    typeof d.rule.text === "string" &&
    !!d.policy &&
    typeof d.policy.rules_sha256 === "string" &&
    !!d.versions &&
    typeof d.versions.engine_version === "string"
  );
}

export interface RecordInput {
  decision: Decision;
  bill: ConfirmedBill;
  household: number;
  income: number;
  state: string;
  now?: Date;
}

export function buildDecisionRecord({ decision, bill, household, income, state, now = new Date() }: RecordInput): DecisionRecord {
  return {
    schema: RECORD_SCHEMA,
    created_at: now.toISOString(),
    note: "Built in your browser from your result. BillBack did not save it or send it anywhere.",
    inputs: {
      household_size: household,
      annual_income: income,
      state,
      confirmed_by: "patient",
      bill: {
        hospital_name: bill.fields.hospital_name ?? "",
        amount_due: bill.fields.amount_due ?? "",
        service_date: bill.fields.service_date ?? "",
        account_number_last4: last4(bill.fields.account_number),
      },
    },
    how_to_verify: `${VERIFY_COMMAND} <this file>`,
    decision,
  };
}

export function recordFilename(slug: string, now: Date = new Date()): string {
  const safe = slug.replace(/[^a-z0-9-]/gi, "").slice(0, 60) || "policy";
  return `BillBack-decision-record-${safe}-${now.toISOString().slice(0, 10)}.json`;
}

/** Hand the record to the browser as a file. Memory only: the object URL is revoked shortly after. */
export function downloadDecisionRecord(record: DecisionRecord): void {
  const blob = new Blob([JSON.stringify(record, null, 2) + "\n"], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = recordFilename(record.decision.policy.slug, new Date(record.created_at));
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
