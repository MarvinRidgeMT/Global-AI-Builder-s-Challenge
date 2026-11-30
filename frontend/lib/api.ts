import { currentSimulation, withSimulation } from "./demoTriggers";
import { isDecision } from "./decisionRecord";
import { asCmsFacility, asEstimate, type CmsFacility } from "./cmsPick";
import { parseTriage } from "./triage";
import { sentence } from "./format";
import { attachProvenance, provenanceOf } from "./provenance";
import { normalizeCalendarDate } from "./date";
import { recordBillRead, recordTiming } from "./timings";
import {
  FIELD_NAMES,
  type BillField,
  type BillReadData,
  type ConfirmedBill,
  type EligibilityData,
  type EligibilityRequest,
  type EligibilityStatus,
  type Envelope,
  type EobDocument,
  type EobReadData,
  type Evidence,
  type Grounded,
  type GroundedField,
  type Hospital,
  type ImageQuality,
  type InjectionScan,
  type PolicyReadData,
  type ReconciliationData,
  type ScheduleHCrosscheck,
} from "./types";
import { GROUNDED_FIELDS } from "./grounded";
import { FileTooLargeError, fitAllForUpload, fitForUpload } from "./shrink";

/**
 * rejected:    the backend understood the request and said no (4xx). `message` is safe to show.
 * unavailable: the service isn't there (503, network failure, timeout, or the proxy can't reach it).
 * failed:      the backend tried and failed (502 and other errors).
 */
export type ApiErrorKind = "rejected" | "unavailable" | "failed";

export class ApiError extends Error {
  /**
   * `code` is the backend's stable error code (backend/errors.py), translated with "err.<code>".
   * `message` is the backend's English text: only a fallback when there is no known code.
   */
  constructor(
    readonly kind: ApiErrorKind,
    readonly status: number | null,
    message = "",
    readonly code: string | null = null,
    /** Seconds from the Retry-After header on a 429 (rate_limited), when the backend sent one. */
    readonly retryAfter: number | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const READ_TIMEOUT_MS = 60_000;
const ELIGIBILITY_TIMEOUT_MS = 20_000;
/** Reading a whole policy can take 10-60 s, plus the backend's own retries. */
const POLICY_TIMEOUT_MS = 120_000;
const SEARCH_TIMEOUT_MS = 8_000;

async function request<T>(path: string, init: RequestInit, timeoutMs: number): Promise<T> {
  let res: Response;
  try {
    const timeout = AbortSignal.timeout(timeoutMs);
    res = await fetch(path, { ...init, signal: init.signal ? AbortSignal.any([init.signal, timeout]) : timeout });
  } catch {
    throw new ApiError("unavailable", null);
  }

  // The host refused the upload before BillBack saw it (Vercel: plain-text FUNCTION_PAYLOAD_TOO_LARGE).
  // That's "the file is too big", not "we can't reach BillBack".
  if (res.status === 413) throw new ApiError("rejected", 413, "", "too_large");

  let body: unknown = null;
  try {
    body = await res.json();
  } catch (err) {
    // A timeout while the body was still arriving is "not there", not a bad answer.
    const name = err instanceof Error ? err.name : "";
    if (name === "TimeoutError" || name === "AbortError") throw new ApiError("unavailable", res.status);
    // Otherwise it isn't JSON: the proxy answered instead of the backend.
  }

  if (res.ok) {
    const envelope = body as Envelope<T> | null;
    // `source` / `cached` (rubric R1) ride along on the data, so screens can say when a saved result was used.
    if (envelope && envelope.success === true && envelope.data != null) return attachProvenance(envelope.data, provenanceOf(envelope));
    throw new ApiError("failed", res.status);
  }

  const code = codeOf(body);
  if (res.status === 503 || body === null) throw new ApiError("unavailable", res.status, detailOf(body), code);
  if (res.status >= 400 && res.status < 500) {
    throw new ApiError("rejected", res.status, detailOf(body), code, retryAfterOf(res.headers.get("Retry-After")));
  }
  throw new ApiError("failed", res.status, "", code);
}

/** Photos are made smaller in the browser to fit the host's upload limit (lib/shrink.ts); a file that can't be
 *  shrunk and is too big gets the same "too big" error the backend would send. */
async function shrunk(files: File[]): Promise<File[]> {
  try {
    return files.length === 1 ? [await fitForUpload(files[0])] : await fitAllForUpload(files);
  } catch (err) {
    if (err instanceof FileTooLargeError) throw new ApiError("rejected", 413, "", "too_large");
    throw err;
  }
}

/** Retry-After in whole seconds (the backend only sends that form). Anything else -> null. */
export function retryAfterOf(header: string | null): number | null {
  const value = header?.trim() ?? "";
  if (!/^\d+$/.test(value)) return null;
  const seconds = Number(value);
  return seconds > 0 ? seconds : null;
}

function codeOf(body: unknown): string | null {
  if (body && typeof body === "object") {
    const { code } = body as { code?: unknown };
    if (typeof code === "string" && code) return code;
  }
  return null;
}

/** FastAPI errors look like {"detail": "..."}; validation errors carry a list we don't show. */
function detailOf(body: unknown): string {
  if (body && typeof body === "object") {
    const { detail, error } = body as { detail?: unknown; error?: unknown };
    if (typeof detail === "string") return sentence(detail);
    if (typeof error === "string") return sentence(error);
  }
  return "";
}

/** POST /api/bill/read. The file goes straight to the backend, which reads it in memory. */
/** One photo/PDF, or several pages of the same document (read page by page and merged by the backend). */
/** Files the site loaded from its own samples (the batch button). Their reads ask for the saved reading (?sample=1). */
const siteSamples = new WeakSet<File>();
export function markSiteSample(file: File): File {
  siteSamples.add(file);
  return file;
}

export async function readBill(input: File | File[]): Promise<BillReadData> {
  const sample = !Array.isArray(input) && siteSamples.has(input);
  const files = await shrunk(Array.isArray(input) ? input : [input]);
  const form = new FormData();
  if (files.length === 1) form.append("file", files[0], files[0].name);
  else files.forEach((f) => form.append("files", f, f.name));
  const path = sample ? "/api/bill/read?sample=1" : "/api/bill/read";
  const data = await request<BillReadData>(withSimulation(path, currentSimulation()), { method: "POST", body: form }, READ_TIMEOUT_MS);
  const raw = data.fields as Record<string, Partial<BillField> | null | undefined> | null | undefined;
  const complete =
    raw &&
    typeof raw === "object" &&
    FIELD_NAMES.every((name) => {
      const f = raw[name];
      return f && typeof f === "object" && typeof f.confidence === "number" && Number.isFinite(f.confidence);
    });
  if (!complete) throw new ApiError("failed", 200);
  // Keep only what the UI uses, in the types it expects.
  const fields = Object.fromEntries(
    FIELD_NAMES.map((name) => {
      const f = raw[name] as Partial<BillField>;
      const field: BillField = {
        value: typeof f.value === "string" && f.value.trim() ? f.value : null,
        confidence: f.confidence as number,
        note: typeof f.note === "string" ? f.note : "",
        normalized: typeof f.normalized === "number" || typeof f.normalized === "string" ? f.normalized : null,
      };
      return [name, field];
    }),
  ) as BillReadData["fields"];
  const seconds = typeof data.seconds === "number" ? data.seconds : 0;
  recordTiming("bill_read_s", data.timings?.bill_read_s ?? seconds);
  recordBillRead(FIELD_NAMES.map((n) => fields[n].confidence));
  return {
    ...data,
    fields,
    fields_to_confirm: strings(data.fields_to_confirm),
    seconds,
    quality: qualityOf(data.quality),
    unreadable: data.unreadable === true,
    injection: injectionOf(data.injection),
    weak_fields: strings(data.weak_fields),
    triage: parseTriage(data.triage),
    page_count: pageCount(data, files.length),
  };
}

function pageCount(data: BillReadData, uploaded: number): number {
  const pages = (data as { pages?: { count?: unknown } }).pages;
  return typeof pages?.count === "number" && pages.count > 0 ? pages.count : uploaded;
}

function strings(v: unknown): string[] {
  return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : [];
}

type InjectionSpan = InjectionScan["spans"][number];

function spansOf(v: unknown): InjectionSpan[] {
  if (!Array.isArray(v)) return [];
  return v
    .filter((x): x is Record<string, unknown> => !!x && typeof x === "object")
    .map((x) => ({
      reason: typeof x.reason === "string" ? x.reason : "",
      page: typeof x.page === "number" ? x.page : null,
      text: typeof x.text === "string" ? x.text : "",
    }));
}

/** S1: the backend's hidden-instruction scan. Missing or malformed means "not scanned" (null), never "clean". */
export function injectionOf(raw: unknown): InjectionScan | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  return { flagged: r.flagged === true, reasons: strings(r.reasons), spans: spansOf(r.spans), notes: spansOf(r.notes) };
}

/** Missing quality means "not checked" (PDFs, older backends): never a warning by itself. */
function qualityOf(raw: unknown): ImageQuality {
  const q = (raw && typeof raw === "object" ? raw : {}) as Partial<ImageQuality>;
  return {
    ok: q.ok !== false,
    checked: q.checked === true,
    reasons: strings(q.reasons),
  };
}

/** POST /api/eob/read. The insurer statement is read in memory and is never saved. */
export async function readEob(input: File): Promise<EobReadData> {
  const [file] = await shrunk([input]);
  const form = new FormData();
  form.append("file", file, file.name);
  const data = await request<EobReadData>("/api/eob/read", { method: "POST", body: form }, READ_TIMEOUT_MS);
  if (!data.document || !Array.isArray(data.document.claims) || data.document.claims.length === 0) {
    throw new ApiError("failed", 200);
  }
  return {
    ...data,
    fields_to_confirm: Array.isArray(data.fields_to_confirm) ? data.fields_to_confirm : [],
    injection: injectionOf(data.injection),
  };
}

function cents(value: string): number | null {
  const clean = value.replace(/[^0-9.-]/g, "");
  const parsed = Number(clean);
  return Number.isFinite(parsed) && parsed >= 0 ? Math.round(parsed * 100) : null;
}

export async function compareEob(bill: ConfirmedBill, eob: EobDocument): Promise<ReconciliationData> {
  return request<ReconciliationData>(
    "/api/eob/compare",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        bill: {
          provider: bill.fields.hospital_name,
          service_date: normalizeCalendarDate(bill.fields.service_date),
          amount_due_cents: cents(bill.fields.amount_due),
          itemized: false,
          line_items: [],
        },
        eob,
      }),
    },
    ELIGIBILITY_TIMEOUT_MS,
  );
}

export interface InsuranceLetterRequest {
  kind: "itemized_bill" | "billing_hold";
  lang: "en" | "es";
  hospital: string;
  account_number: string;
  service_date: string;
  bill_amount: string;
  eob_patient_responsibility: string;
  claim_status: string;
}

export async function downloadInsuranceLetter(body: InsuranceLetterRequest): Promise<void> {
  let res: Response;
  try {
    res = await fetch("/api/eob/letter", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(ELIGIBILITY_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError("unavailable", null);
  }
  if (!res.ok || !res.headers.get("content-type")?.includes("application/pdf")) {
    throw new ApiError(res.status === 503 ? "unavailable" : "failed", res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `BillBack-${body.kind.replace("_", "-")}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export interface FollowUpLetterRequest {
  kind: "status_request" | "more_documents" | "eca_pause_request";
  lang: "en" | "es";
  hospital: string;
  account_number: string;
  service_date: string;
  application_date: string;
  documents: Array<"income" | "residency" | "tax" | "bank" | "insurance" | "benefits">;
  /** Optional: adds the same "How this was decided" block as the application (re-run on the server). */
  decision_inputs?: { hospital_slug: string; household_size: number; annual_income: number; state: string };
}

export async function downloadFollowUpLetter(body: FollowUpLetterRequest): Promise<void> {
  let response: Response;
  try {
    response = await fetch("/api/follow-up/letter", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(ELIGIBILITY_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError("unavailable", null);
  }
  if (!response.ok || !response.headers.get("content-type")?.includes("application/pdf")) {
    throw new ApiError(response.status === 503 ? "unavailable" : "failed", response.status);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `BillBack-${body.kind.replaceAll("_", "-")}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

/** POST /api/eligibility. Plain code on the backend makes the call; the front end only shows it. */
export async function checkEligibility(body: EligibilityRequest): Promise<EligibilityData> {
  const data = await request<EligibilityData>(
    "/api/eligibility",
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) },
    ELIGIBILITY_TIMEOUT_MS,
  );
  recordTiming("rules_s", data.timings?.rules_s);
  const ev = data.evidence as Partial<Evidence> | null | undefined;
  if (
    !STATUSES.includes(data.status) ||
    !ev ||
    typeof ev !== "object" ||
    typeof data.percent_of_fpl !== "number" ||
    !Number.isFinite(data.percent_of_fpl)
  ) {
    throw new ApiError("failed", 200);
  }
  // Anything missing is read as "unsure", so the patient is told to double-check, never the reverse.
  const evidence: Evidence = {
    quote: typeof ev.quote === "string" ? ev.quote : "",
    page: typeof ev.page === "number" ? ev.page : null,
    confidence: typeof ev.confidence === "number" ? ev.confidence : 0,
    verified: typeof ev.verified === "boolean" ? ev.verified : null,
    status: ev.status === "not_stated" || ev.status === "unclear" ? ev.status : ev.status === "stated" ? "stated" : "unclear",
  };
  return {
    ...data,
    evidence,
    tier: data.tier && typeof data.tier === "object" ? data.tier : null,
    hospital_name: typeof data.hospital_name === "string" ? data.hospital_name : "",
    caveats: Array.isArray(data.caveats) ? data.caveats.filter((c) => typeof c === "string") : [],
    disclaimer: typeof data.disclaimer === "string" ? data.disclaimer : "",
    source_url: typeof data.source_url === "string" ? data.source_url : null,
    decision: isDecision(data.decision) ? data.decision : undefined,
  };
}

/** Policies read during this visit (live link, uploaded PDF or typed limits) live only in backend memory. */
export function isSessionPolicy(slug: string): boolean {
  return slug.startsWith("live-");
}

/** Limits built from the hospital's IRS filing (Schedule H), not read from its policy. */
export function isIrsEstimate(slug: string): boolean {
  return slug.startsWith("live-irs-");
}

/** Public filing context only. A missing match is expected and is not an error. */
export async function getScheduleHCrosscheck(hospitalSlug: string): Promise<ScheduleHCrosscheck | null> {
  try {
    return await request<ScheduleHCrosscheck>(
      `/api/schedule-h/${encodeURIComponent(hospitalSlug)}`,
      { method: "GET" },
      ELIGIBILITY_TIMEOUT_MS,
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

const STATUSES: readonly EligibilityStatus[] = [
  "likely_free",
  "likely_discounted",
  "probably_not_eligible",
  "cannot_determine",
];

export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "1";

export interface PacketRequest {
  bill: ConfirmedBill["fields"];
  hospital_slug: string;
  household_size: number;
  annual_income: number;
  eligibility: { status: string; percent_of_fpl: number; quote: string; page: number | null; fpl_year: number | null };
  lang: "en" | "es";
  /** "appeal" = the "If they say no" request to reconsider. Default: the application. */
  kind?: "application" | "appeal";
  /** Optional SNAP/Medicaid/WIC answer: adds the benefit letter to the checklist. */
  benefits?: boolean;
  /** The state the eligibility check used; the PDF's "How this was decided" block re-runs the same rule. */
  state?: string;
}

/** POST /api/packet. The PDF is built in memory on the backend and handed straight to the browser. */
export async function buildPacketBlob(body: PacketRequest): Promise<Blob> {
  let res: Response;
  try {
    res = await fetch("/api/packet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(ELIGIBILITY_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError("unavailable", null);
  }
  if (!res.ok || !res.headers.get("content-type")?.includes("application/pdf")) {
    let code: string | null = null;
    try {
      code = codeOf(await res.json());
    } catch {
      // Not JSON: the proxy answered instead of the backend.
    }
    const kind: ApiErrorKind = res.status === 503 ? "unavailable" : res.status >= 400 && res.status < 500 ? "rejected" : "failed";
    throw new ApiError(kind, res.status, "", code);
  }
  recordTiming("packet_s", res.headers.get("X-Packet-Seconds"));
  return res.blob();
}

/** Download one generated packet without storing it on either side. */
export async function downloadPacket(body: PacketRequest): Promise<void> {
  const blob = await buildPacketBlob(body);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `BillBack-${body.kind === "appeal" ? "appeal" : "application"}-${body.hospital_slug}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

/** POST /api/policy/read with a pasted link (only when GET /api/config says live_mode). */
export function readPolicyUrl(url: string): Promise<PolicyReadData> {
  return policyRequest(withSimulation("/api/policy/read", currentSimulation()), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
}

/** POST /api/policy/read with an uploaded policy PDF. Read in memory on the backend, never saved. */
export async function readPolicyFile(input: File): Promise<PolicyReadData> {
  const [file] = await shrunk([input]);
  const form = new FormData();
  form.append("file", file, file.name);
  return policyRequest(withSimulation("/api/policy/read", currentSimulation()), { method: "POST", body: form });
}

export interface ManualPolicyRequest {
  hospital_name: string;
  state: string;
  free_max_percent: number;
  discount_max_percent?: number | null;
}

/** POST /api/policy/manual: the patient typed the limits from the policy themselves. */
export function manualPolicy(body: ManualPolicyRequest): Promise<PolicyReadData> {
  return policyRequest("/api/policy/manual", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

/** Only the CMS id: the server takes the hospital's name and state from the CMS record. */
export interface EstimatePolicyRequest {
  ccn: string;
}

/** POST /api/policy/estimate: rules from the hospital's IRS filing (an estimate; off unless IRS_ESTIMATES=1). */
export function estimatePolicy(body: EstimatePolicyRequest): Promise<PolicyReadData> {
  return policyRequest("/api/policy/estimate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

async function policyRequest(path: string, init: RequestInit): Promise<PolicyReadData> {
  const data = await request<PolicyReadData>(path, init, POLICY_TIMEOUT_MS);
  if (!data || typeof data.slug !== "string" || !data.slug) throw new ApiError("failed", 200);
  recordTiming("policy_read_s", data.timings?.policy_read_s ?? data.seconds);
  const raw = (data.grounded && typeof data.grounded === "object" ? data.grounded : {}) as Record<string, unknown>;
  const grounded = Object.fromEntries(
    GROUNDED_FIELDS.map((name) => [name, groundedField(raw[name])]),
  ) as Grounded;
  return {
    slug: data.slug,
    source: data.source === "curated" || data.source === "manual" || data.source === "irs_filing" ? data.source : "live",
    estimate: data.source === "irs_filing" ? asEstimate((data as { estimate?: unknown }).estimate) : null,
    hospital_name: typeof data.hospital_name === "string" ? data.hospital_name : "",
    state: typeof data.state === "string" && /^[A-Za-z]{2}$/.test(data.state) ? data.state.toUpperCase() : null,
    grounded,
    needs_checking: strings(data.needs_checking),
    seconds: typeof data.seconds === "number" ? data.seconds : 0,
    beta: data.beta === true,
    injection: injectionOf(data.injection),
    provenance: data.provenance ?? null,
  };
}

/** Anything missing reads as "needs checking", never the reverse. */
function groundedField(raw: unknown): GroundedField {
  const f = (raw && typeof raw === "object" ? raw : {}) as Partial<GroundedField>;
  return {
    value: f.value ?? null,
    source_quote: typeof f.source_quote === "string" ? f.source_quote : "",
    page: typeof f.page === "number" ? f.page : null,
    confidence: typeof f.confidence === "number" ? f.confidence : 0,
    status: f.status === "stated" || f.status === "not_stated" ? f.status : "unclear",
    verified: typeof f.verified === "boolean" ? f.verified : null,
    needs_checking: f.needs_checking !== false,
    problems: strings(f.problems),
  };
}

export interface HospitalHit extends Hospital {
  city: string | null;
  /** From the national CMS list: "policy" = a policy we read covers it; "estimate" = no policy read, but the
   *  hospital reported its limits to the IRS; "none" = no policy yet. Absent for the curated list ("policy"). */
  status?: "policy" | "estimate" | "none";
  /** Set for national-list hospitals: the facility, with its phone number for the "not listed" screen. */
  cms?: CmsFacility;
}

/** GET /api/hospitals/search?q=. [] means no match. Throws ApiError when the search itself fails.
 *  Policies we read come first; then every other US hospital (CMS). A hospital with no policy yet gets the
 *  placeholder slug `cms-<CCN>` and must go to the "not listed" path, never to an eligibility check. */
export async function searchHospitals(q: string, signal?: AbortSignal): Promise<HospitalHit[]> {
  const rows = await request<unknown>(`/api/hospitals/search?q=${encodeURIComponent(q)}`, { signal }, SEARCH_TIMEOUT_MS);
  if (!Array.isArray(rows)) throw new ApiError("failed", 200);
  const seen = new Set<string>();
  const hits: HospitalHit[] = [];
  for (const h of rows) {
    if (!h || typeof h !== "object") continue;
    const r = h as Record<string, unknown>;
    if (typeof r.name !== "string") continue;
    const cms = r.source === "cms" ? asCmsFacility(r) : null;
    const slug = typeof r.slug === "string" ? r.slug : cms ? `cms-${cms.ccn}` : null;
    if (!slug) continue;
    const key = cms ? `cms-${cms.ccn}` : slug;
    if (seen.has(key)) continue;
    seen.add(key);
    hits.push({
      slug,
      name: r.name,
      state: typeof r.state === "string" ? r.state : "",
      city: typeof r.city === "string" ? r.city : null,
      status: r.status === "none" || r.status === "estimate" ? r.status : "policy",
      ...(cms ? { cms } : {}),
    });
  }
  return hits;
}
