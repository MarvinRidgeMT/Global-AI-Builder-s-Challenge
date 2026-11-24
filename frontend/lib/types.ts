import type { Provenance } from "./provenance";

// Shapes of the backend contract (backend/app.py, bill_reader/schema.py,
// eligibility_stub.py, policy_reader/schema.py). The front end only reads these.

import type { IrsEstimate } from "./cmsPick";
import type { BillTriage } from "./triage";

export const FIELD_NAMES = [
  "hospital_name",
  "hospital_address",
  "amount_due",
  "service_date",
  "account_number",
] as const;
export type FieldName = (typeof FIELD_NAMES)[number];

/** Anything under this confidence goes to the patient to confirm. Never used silently. */
export const CONFIRM_THRESHOLD = 0.8;

export interface BillField {
  value: string | null;
  confidence: number;
  note: string;
  /** Set by backend code: cents (int) for amount_due, ISO date for service_date. */
  normalized: number | string | null;
}

/** Photo check done by backend code before the AI read. PDFs are not checked (checked: false, ok: true). */
export interface ImageQuality {
  ok: boolean;
  checked: boolean;
  /** "blurry" | "too_small" | "dark" */
  reasons: string[];
}

/** S1 (backend/security/injection.py): text in a document aimed at an AI. Stable shape, see docs/SESSIONS.md. */
export interface InjectionScan {
  flagged: boolean;
  /** instruction_text | hidden_text_color | hidden_text_covered | hidden_text_tiny | hidden_text_offpage |
   *  hidden_text_invisible | pdf_javascript | pdf_annotation | model_reported_instruction | flagged_when_read |
   *  detector_unavailable */
  reasons: string[];
  spans: { reason: string; page: number | null; text: string }[];
  /** Informational only (e.g. pdf_embedded_file); never a flag. */
  notes?: { reason: string; page: number | null; text: string }[];
}

export interface BillReadData {
  /** Rubric R1: from the API envelope's source/cached (lib/provenance.ts). Missing = not reported. */
  provenance?: Provenance | null;
  fields: Record<FieldName, BillField>;
  fields_to_confirm: string[];
  seconds: number;
  model: string;
  quality: ImageQuality;
  /** True when the photo was too poor to trust: the patient retakes it or types the details. */
  unreadable: boolean;
  /** Fields the backend thinks are weak even when the AI said it was sure. */
  weak_fields: string[];
  timings?: { bill_read_s?: number };
  /** Flagged: every field is in fields_to_confirm. Missing on cached sample reads. */
  injection?: InjectionScan | null;
  /** Week 2: what kind of document this is and the next step, decided in plain code (backend/bill_reader/triage.py). */
  triage?: BillTriage;
  /** How many pages were read together (1 for a single photo). */
  page_count?: number;
}

export type EligibilityStatus =
  | "likely_free"
  | "likely_discounted"
  | "probably_not_eligible"
  | "cannot_determine";

export interface Evidence {
  quote: string;
  page: number | null;
  confidence: number;
  verified: boolean | null;
  status: "stated" | "not_stated" | "unclear";
}

export interface DiscountTier {
  fpl_min_percent: number | null;
  fpl_max_percent: number | null;
  discount_type:
    | "percent_off"
    | "pays_percent_of_charges"
    | "amount_generally_billed"
    | "sliding_scale"
    | "other";
  value: number | null;
  description: string;
}

export interface EligibilityData {
  /** Rubric R1: from the API envelope's source/cached (lib/provenance.ts). Missing = not reported. */
  provenance?: Provenance | null;
  status: EligibilityStatus;
  tier: DiscountTier | null;
  evidence: Evidence;
  caveats: string[];
  disclaimer: string;
  percent_of_fpl: number;
  hospital_name: string;
  source_url: string | null;
  engine: string;
  /** Year of the HHS poverty guidelines the engine used. */
  fpl_year?: number | null;
  timings?: { rules_s?: number };
  /** Which coded rule decided this, with versions and hashes (backend/decision.py). */
  decision?: Decision;
}

/** The comparison that decided the result. Plain code, never the AI. */
export interface DecisionRule {
  kind: "income_limit" | "above_all_limits" | "income_table" | "unresolved";
  tier_id: string | null;
  tier_type: "free" | "discounted" | null;
  op: "<=" | "<" | ">" | ">=" | null;
  threshold_percent: number | null;
  percent_of_fpl: number;
  /** "146%", or "200.4%" near a limit. */
  percent_text: string;
  /** English sentence, e.g. "146% ≤ 200% → likely free". */
  text: string;
  missing?: string[];
}

export interface DecisionTierChecked {
  tier_id: string;
  type: "free" | "discounted";
  threshold_percent: number;
  op: "<=" | "<";
  income_qualifies: boolean | null;
  qualifies: boolean;
  missing: string[];
}

/** /api/eligibility `decision`: everything scripts/verify_decision.py needs to replay the result. */
export interface Decision {
  schema: "billback.decision/1";
  decided_at: string;
  status: EligibilityStatus;
  rule: DecisionRule;
  tiers_checked: DecisionTierChecked[];
  inputs: { household_size: number; annual_income: number; state: string };
  policy: {
    slug: string;
    hospital_name: string;
    source_url: string | null;
    retrieved_at: string | null;
    sha256: string | null;
    sha256_short: string | null;
    rules_sha256: string;
    page_count: number | null;
    /** The policy rules the engine used (the AI's reading after code checks). */
    rules: Record<string, unknown>;
  };
  versions: {
    engine_version: string;
    engine_source_sha256: string;
    rules_schema_version: string;
    /** null for saved policies: the model that read them wasn't recorded, so we don't guess. */
    reader_model: string | null;
    fpl_year: number;
    fpl_source_url: string | null;
    fpl_table_sha256: string;
  };
}

export interface EligibilityRequest {
  hospital_slug: string;
  household_size: number;
  annual_income: number;
  state: string;
}

export interface Envelope<T> {
  success: boolean;
  data: T | null;
  error: string | null;
  /** Stable error code on failures (backend/errors.py). */
  code?: string;
}

/** One policy field as the reader found it, with the sentence it came from. */
export interface GroundedField {
  /** Shape depends on the field: see describeGrounded in lib/grounded.ts. */
  value: unknown;
  source_quote: string;
  page: number | null;
  confidence: number;
  status: "stated" | "not_stated" | "unclear";
  verified: boolean | null;
  needs_checking: boolean;
  /** quote_not_found | policy_unclear | low_confidence | not_stated | failed_sanity_check | instructions_found */
  problems: string[];
}

export type Grounded = Record<
  "free_care" | "discount" | "asset_test" | "residency" | "application_window",
  GroundedField
>;

/** POST /api/policy/read and /api/policy/manual. Live and manual policies are kept in backend memory only. */
export interface PolicyReadData {
  /** Rubric R1: from the API envelope's source/cached (lib/provenance.ts). Missing = not reported. */
  provenance?: Provenance | null;
  /** "live-xxxxxxxx" for a policy read now, or a curated slug when we had already read it. */
  slug: string;
  source: "curated" | "live" | "manual" | "irs_filing";
  /** Set when source is "irs_filing": what the hospital reported to the IRS (an estimate, labeled as one). */
  estimate?: IrsEstimate | null;
  hospital_name: string;
  state: string | null;
  grounded: Grounded;
  needs_checking: string[];
  seconds: number;
  beta: boolean;
  timings?: { policy_read_s?: number };
  /** The scan of the document just read; null for curated (scanned in tests) and typed-in policies. */
  injection?: InjectionScan | null;
}

export interface Hospital {
  slug: string;
  name: string;
  state: string;
}

/** What the patient confirmed on the reading or manual screen. Lives in memory only. */
export interface ConfirmedBill {
  fields: Record<FieldName, string>;
  hospital: Hospital;
}

/** What the manual form starts with when the patient leaves a bill read: everything read, and what to check. */
export interface ManualInitial {
  fields: Record<FieldName, string>;
  /** Fields under 80% sure or flagged by the backend: highlighted on the form. */
  lowConfidence: FieldName[];
  hospital?: Hospital | null;
}

export const EOB_FIELD_NAMES = [
  "service_date",
  "provider",
  "billed_amount",
  "allowed_amount",
  "plan_paid",
  "patient_responsibility",
  "deductible",
  "copay",
  "coinsurance",
] as const;
export type EobFieldName = (typeof EOB_FIELD_NAMES)[number];

export interface EobField {
  value: string;
  confidence: number;
  location: string;
  note: string;
  normalized: number | string | null;
}

export interface EobRemark {
  code: string;
  text: string;
  confidence: number;
  location: string;
}

export interface EobClaim {
  service_date: EobField;
  provider: EobField;
  billed_amount: EobField;
  allowed_amount: EobField;
  plan_paid: EobField;
  patient_responsibility: EobField;
  deductible: EobField;
  copay: EobField;
  coinsurance: EobField;
  status: "paid" | "denied" | "pending" | "unknown";
  status_confidence: number;
  status_location: string;
  remark_codes: EobRemark[];
}

export interface EobDocument {
  plan_name: EobField;
  claims: EobClaim[];
}

export interface EobReadData {
  document: EobDocument;
  fields_to_confirm: string[];
  seconds: number;
  model: string;
  /** S1: flagged -> every field is in fields_to_confirm. */
  injection?: InjectionScan | null;
}

export interface Discrepancy {
  code:
    | "more_than_patient_responsibility"
    | "claim_denied"
    | "claim_pending"
    | "missing_insurance_adjustment"
    | "duplicate_looking_charge"
    | "no_itemization"
    | "no_matching_claim";
  severity: "check" | "important";
  bill_value: string;
  eob_value: string;
  bill_source: string;
  eob_source: string;
  claim_index: number | null;
}

export interface ReconciliationData {
  matched_claim_index: number | null;
  match_score: number;
  discrepancies: Discrepancy[];
}

export interface ScheduleHCrosscheck {
  hospital_slug: string;
  hospital_name: string;
  ein: string;
  tax_period: string;
  filing_url: string;
  rendered_schedule_h_url: string | null;
  xml_path: string;
  retrieved_date: string;
  free_care_fpl_percent: number | null;
  discounted_care_fpl_percent: number | null;
  policy_free_care_fpl_percent: number | null;
  policy_discounted_care_fpl_percent: number | null;
  status: "agree" | "conflict";
}
