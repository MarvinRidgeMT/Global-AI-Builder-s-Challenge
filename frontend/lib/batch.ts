// Caseworker batch mode: plain logic with no React and no network, so `node --test lib/batch.test.mjs` runs it.
// Bills, reads and results live only in this tab's memory and are gone when it closes. Nothing is stored.

import type { BillReadData, FieldName, Hospital } from "./types";
import type { Deadline } from "./deadline";

/** Up to this many bills per batch. More are left out, and the caseworker is told. */
export const MAX_BATCH = 10;
/** Bills read at the same time. Small, so one batch never looks like abuse to the rate limiter. */
export const CONCURRENCY = 2;
/** Waits before re-trying a read the backend said was too many at once (429 `rate_limited`), used when the
 * response has no Retry-After. With one, batch mode waits exactly that long. */
export const RATE_LIMIT_WAITS_S: readonly number[] = [15, 30];
/** Longest single wait batch mode sits through for one bill. Longer: the row stops and says how long to wait. */
export const MAX_RETRY_WAIT_S = 90;
/** Same line as everywhere else: under it, the person confirms the field. */
export const CONFIRM_BELOW = 0.8;

export type BatchRowStatus = "waiting" | "reading" | "retrying" | "ready" | "failed" | "paused";

export interface BatchRow {
  id: string;
  /** The navigator case this bill becomes (results and packets are tracked there). */
  caseId: string;
  fileName: string;
  file: File;
  status: BatchRowStatus;
  read: BillReadData | null;
  hospital: Hospital | null;
  deadline: Deadline | null;
  toConfirm: FieldName[];
  /** What the hospital's policy says about insured patients: true / false / null (policy doesn't say or no match). */
  insuredCanApply: boolean | null;
  errorCode: string | null;
  /** For a failed `rate_limited` row: the server's Retry-After, so the message can say how long. */
  errorRetryAfter: number | null;
  retryInSeconds: number | null;
}

export function newRow(file: File, index: number, caseId: string): BatchRow {
  return {
    id: `bill-${index + 1}`,
    caseId,
    fileName: file.name,
    file,
    status: "waiting",
    read: null,
    hospital: null,
    deadline: null,
    toConfirm: [],
    insuredCanApply: null,
    errorCode: null,
    errorRetryAfter: null,
    retryInSeconds: null,
  };
}

/** The first MAX_BATCH files, and how many were left out. */
export function takeBatch<T>(files: readonly T[]): { taken: T[]; leftOut: number } {
  return { taken: files.slice(0, MAX_BATCH), leftOut: Math.max(0, files.length - MAX_BATCH) };
}

/** Fields the person must confirm: what the reader flagged, anything blank, anything under 0.8. */
export function fieldsToConfirm(read: BillReadData, fieldNames: readonly FieldName[]): FieldName[] {
  const flagged = new Set(read.fields_to_confirm);
  return fieldNames.filter((name) => {
    const field = read.fields[name];
    return flagged.has(name) || !field || field.value === null || field.confidence < CONFIRM_BELOW;
  });
}

/** A new rows array with one row changed (never mutates the old one). */
export function updateRow(rows: readonly BatchRow[], id: string, patch: Partial<BatchRow>): BatchRow[] {
  return rows.map((row) => (row.id === id ? { ...row, ...patch } : row));
}

export interface BatchCounts {
  total: number;
  done: number;
  ready: number;
  failed: number;
}

export function countRows(rows: readonly BatchRow[]): BatchCounts {
  const ready = rows.filter((r) => r.status === "ready").length;
  const failed = rows.filter((r) => r.status === "failed" || r.status === "paused").length;
  return { total: rows.length, done: ready + failed, ready, failed };
}

/**
 * Run `worker` over `items` with at most `limit` running at once, in order. Workers handle their own errors;
 * a worker that throws anyway doesn't stop the others. `shouldStop` is checked before each new item starts.
 */
export async function runLimited<T>(
  items: readonly T[],
  limit: number,
  worker: (item: T, index: number) => Promise<void>,
  shouldStop: () => boolean = () => false,
): Promise<void> {
  let next = 0;
  async function lane(): Promise<void> {
    while (next < items.length && !shouldStop()) {
      const index = next;
      next += 1;
      try {
        await worker(items[index], index);
      } catch {
        // one bill's failure is shown on its own row; the rest of the batch keeps going
      }
    }
  }
  await Promise.all(Array.from({ length: Math.max(1, Math.min(limit, items.length)) }, lane));
}

export type ReadOutcome<R> =
  | { kind: "ok"; value: R }
  | { kind: "paused" }
  | { kind: "failed"; code: string | null; retryAfter: number | null };

interface CodedError {
  code?: string | null;
  retryAfter?: number | null;
}

function codeOf(err: unknown): string | null {
  return err && typeof err === "object" && typeof (err as CodedError).code === "string" ? (err as CodedError).code ?? null : null;
}

function retryAfterOf(err: unknown): number | null {
  const value = err && typeof err === "object" ? (err as CodedError).retryAfter : null;
  return typeof value === "number" && Number.isFinite(value) && value > 0 ? value : null;
}

/**
 * One read with the rate limiter respected: `rate_limited` waits for the server's Retry-After (or RATE_LIMIT_WAITS_S
 * when there is none) and tries again, at most twice; a wait over MAX_RETRY_WAIT_S fails the row with that wait.
 * `ai_paused` (the spend cap or kill switch) stops trying; anything else fails with its code.
 */
export async function readWithBackoff<R>(
  read: () => Promise<R>,
  onWait: (seconds: number) => void,
  sleep: (ms: number) => Promise<void> = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
): Promise<ReadOutcome<R>> {
  for (let attempt = 0; ; attempt += 1) {
    try {
      return { kind: "ok", value: await read() };
    } catch (err) {
      const code = codeOf(err);
      if (code === "ai_paused") return { kind: "paused" };
      const asked = retryAfterOf(err);
      if (code === "rate_limited" && attempt < RATE_LIMIT_WAITS_S.length) {
        const wait = asked ?? RATE_LIMIT_WAITS_S[attempt];
        if (wait > MAX_RETRY_WAIT_S) return { kind: "failed", code, retryAfter: wait };
        onWait(wait);
        await sleep(wait * 1000);
        continue;
      }
      return { kind: "failed", code, retryAfter: asked };
    }
  }
}
