// The backend's plain-code triage (backend/bill_reader/triage.py) and what the "Here's what we found" step does with it.
// The backend decides the action; this file only maps it to copy keys and buttons, and applies the patient's choice.

import type { BillField, BillReadData, FieldName } from "./types";

export const ACTIONS = [
  "continue",
  "not_medical",
  "insurance_eob",
  "add_page",
  "pick_account",
  "collections_letter",
  "ask_full_balance",
  "unreadable",
  "confirm_amount",
  "retake_area",
  "request_itemized",
] as const;
export type TriageAction = (typeof ACTIONS)[number];

export interface TriageAccount {
  account_number: string | null;
  service_date: string | null;
  amount: string | null;
  amount_cents: number | null;
}

export interface TriageParams {
  missing_pages?: number[];
  total_pages?: number;
  accounts?: TriageAccount[];
  printed_total_cents?: number | null;
  agency?: string | null;
  original_hospital?: string | null;
  original_account?: string | null;
  monthly_payment_cents?: number | null;
  amount_due_cents?: number;
  account_balance_cents?: number;
  insurance_pending_cents?: number | null;
  field?: string;
  amount_quote?: string;
  sender?: string | null;
  insurer?: string | null;
}

export interface BillTriage {
  action: TriageAction;
  holds_values: boolean;
  doc_type: string;
  params: TriageParams;
  notes: string[];
  confirm: string[];
}

export const NO_TRIAGE: BillTriage = {
  action: "continue",
  holds_values: false,
  doc_type: "unknown",
  params: {},
  notes: [],
  confirm: [],
};

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const str = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v : null);
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);
const nums = (v: unknown): number[] => (Array.isArray(v) ? v.filter((x): x is number => num(x) !== null) : []);

function parseParams(raw: unknown): TriageParams {
  const p = isObj(raw) ? raw : {};
  const accounts = Array.isArray(p.accounts)
    ? p.accounts.filter(isObj).map((a) => ({
        account_number: str(a.account_number),
        service_date: str(a.service_date),
        amount: str(a.amount),
        amount_cents: num(a.amount_cents),
      }))
    : undefined;
  const out: TriageParams = {
    missing_pages: Array.isArray(p.missing_pages) ? nums(p.missing_pages) : undefined,
    total_pages: num(p.total_pages) ?? undefined,
    accounts,
    printed_total_cents: num(p.printed_total_cents),
    agency: str(p.agency),
    original_hospital: str(p.original_hospital),
    original_account: str(p.original_account),
    monthly_payment_cents: num(p.monthly_payment_cents),
    amount_due_cents: num(p.amount_due_cents) ?? undefined,
    account_balance_cents: num(p.account_balance_cents) ?? undefined,
    insurance_pending_cents: num(p.insurance_pending_cents),
    field: str(p.field) ?? undefined,
    amount_quote: str(p.amount_quote) ?? undefined,
    sender: str(p.sender),
    insurer: str(p.insurer),
  };
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v !== undefined)) as TriageParams;
}

/** Anything missing or unknown is an ordinary bill: the old flow, with nothing taken away. */
export function parseTriage(raw: unknown): BillTriage {
  if (!isObj(raw) || !ACTIONS.includes(raw.action as TriageAction)) return NO_TRIAGE;
  return {
    action: raw.action as TriageAction,
    holds_values: raw.holds_values === true,
    doc_type: str(raw.doc_type) ?? "unknown",
    params: parseParams(raw.params),
    notes: strs(raw.notes),
    confirm: strs(raw.confirm),
  };
}

export type FoundButton =
  | "add_page"
  | "retake"
  | "manual"
  | "continue"
  | "continue_anyway"
  | "continue_without";

export interface FoundPlan {
  variant: "info" | "warning";
  title: string;
  body: string;
  next: string;
  /** First button is the main one. */
  buttons: FoundButton[];
}

const PLANS: Partial<Record<TriageAction, Omit<FoundPlan, "title"> & { title?: string }>> = {
  not_medical: { variant: "warning", body: "found.not_medical", next: "found.next.not_medical",
    buttons: ["retake", "manual", "continue_anyway"] },
  insurance_eob: { variant: "warning", body: "found.insurance_eob", next: "found.next.insurance_eob",
    buttons: ["retake", "manual", "continue_anyway"] },
  add_page: { variant: "warning", body: "found.add_page", next: "found.next.add_page",
    buttons: ["add_page", "continue_without", "manual"] },
  pick_account: { variant: "info", body: "found.pick_account", next: "found.next.pick_account",
    buttons: ["continue", "manual"] },
  // Continuing means applying at the original hospital, which is right whether or not the letter is read correctly.
  collections_letter: { variant: "warning", body: "found.collections", next: "found.next.collections",
    buttons: ["continue", "retake", "manual"] },
  ask_full_balance: { variant: "warning", body: "found.ask_full_balance", next: "found.next.ask_full_balance",
    buttons: ["manual", "add_page"] },
  confirm_amount: { variant: "info", body: "found.confirm_amount", next: "found.next.confirm_amount",
    buttons: ["continue", "manual"] },
  retake_area: { variant: "warning", body: "found.retake_area", next: "found.next.retake_area",
    buttons: ["retake", "manual", "continue_without"] },
  request_itemized: { variant: "info", body: "found.request_itemized", next: "found.next.request_itemized",
    buttons: ["continue", "manual"] },
};

/** What the step shows for this action. Null = no step: the bill goes straight to the usual check (or the
 *  existing "couldn't read this photo" banner for `unreadable`). */
export function foundPlan(t: BillTriage): FoundPlan | null {
  const plan = PLANS[t.action];
  if (!plan) return null;
  let body = plan.body;
  if (t.action === "not_medical" && t.params.sender) body = "found.not_medical_from";
  if (t.action === "collections_letter" && !t.params.original_hospital) body = "found.collections_unknown";
  if (t.action === "add_page" && t.params.missing_pages?.[0] !== 1) body = "found.add_page_later";
  return { title: "found.title", ...plan, body };
}

function withField(data: BillReadData, name: FieldName, field: BillField): BillReadData["fields"] {
  return { ...data.fields, [name]: field };
}

function confirmToo(data: BillReadData, names: FieldName[]): string[] {
  return [...new Set([...data.fields_to_confirm, ...names])];
}

/** The patient picked one account from a statement that lists several. Values still go through the usual check. */
export function applyAccount(data: BillReadData, account: TriageAccount): BillReadData {
  const note = ""; // shown under the field as-is, so no English-only text here
  let fields = withField(data, "account_number", { value: account.account_number, confidence: 0.9, note, normalized: null });
  fields = { ...fields, service_date: { value: account.service_date, confidence: 0.9, note, normalized: null } };
  fields = { ...fields, amount_due: { value: account.amount, confidence: 0.9, note, normalized: account.amount_cents } };
  const names: FieldName[] = ["account_number", "service_date", "amount_due"];
  return { ...data, fields, fields_to_confirm: confirmToo(data, names) };
}

/** The patient chose which of two printed amounts they owe now. */
export function applyAmount(data: BillReadData, cents: number, display: string): BillReadData {
  const field: BillField = { value: display, confidence: 0.9, note: "", normalized: cents };
  return { ...data, fields: withField(data, "amount_due", field), fields_to_confirm: confirmToo(data, ["amount_due"]) };
}
