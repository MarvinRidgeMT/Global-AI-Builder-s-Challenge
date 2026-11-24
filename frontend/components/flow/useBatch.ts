"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { readBill } from "@/lib/api";
import {
  CONCURRENCY,
  countRows,
  fieldsToConfirm,
  newRow,
  readWithBackoff,
  runLimited,
  takeBatch,
  updateRow,
  type BatchCounts,
  type BatchRow,
} from "@/lib/batch";
import { computeDeadline } from "@/lib/deadline";
import { getFacts } from "@/lib/extras";
import { matchHospital } from "@/lib/hospitals";
import { FIELD_NAMES, type BillReadData } from "@/lib/types";

export interface BatchState {
  rows: BatchRow[];
  counts: BatchCounts;
  leftOut: number;
  /** The backend said AI reading is paused (spend cap / kill switch): no more reads are started. */
  paused: boolean;
  running: boolean;
  start: (files: File[], addCases: (fileNames: string[]) => string[]) => void;
  retry: (id: string) => void;
  clear: () => void;
}

/**
 * Batch mode's bills, held in React state only (gone when the tab closes; nothing is stored).
 * Reads CONCURRENCY bills at a time; each row then gets its hospital match, deadline and policy flag.
 */
export function useBatch(): BatchState {
  const [rows, setRows] = useState<BatchRow[]>([]);
  const [leftOut, setLeftOut] = useState(0);
  const [paused, setPaused] = useState(false);
  const [running, setRunning] = useState(false);
  const run = useRef(0);
  const pausedRef = useRef(false);

  const patch = useCallback((runId: number, id: string, change: Partial<BatchRow>) => {
    if (run.current === runId) setRows((current) => updateRow(current, id, change));
  }, []);

  const triage = useCallback(async (runId: number, row: BatchRow, read: BillReadData) => {
    const fields = read.fields;
    const hospital = await matchHospital(fields.hospital_name.value, fields.hospital_address.value);
    const facts = hospital ? await getFacts(hospital.slug).catch(() => null) : null;
    const serviceDate = typeof fields.service_date.normalized === "string" ? fields.service_date.normalized : fields.service_date.value;
    patch(runId, row.id, {
      status: "ready",
      read,
      hospital,
      deadline: facts ? computeDeadline(serviceDate, facts.application_window.days, facts.application_window.counted_from) : null,
      insuredCanApply: facts?.insured_patients_eligible ?? null,
      toConfirm: fieldsToConfirm(read, FIELD_NAMES),
      retryInSeconds: null,
    });
  }, [patch]);

  const process = useCallback(async (runId: number, row: BatchRow) => {
    if (run.current !== runId) return;
    if (pausedRef.current) {
      patch(runId, row.id, { status: "paused" });
      return;
    }
    patch(runId, row.id, { status: "reading", errorCode: null, errorRetryAfter: null, retryInSeconds: null });
    const out = await readWithBackoff(
      () => readBill(row.file),
      (seconds) => patch(runId, row.id, { status: "retrying", retryInSeconds: seconds }),
    );
    if (out.kind === "paused") {
      pausedRef.current = true;
      setPaused(true);
      patch(runId, row.id, { status: "paused" });
      return;
    }
    if (out.kind === "failed") {
      patch(runId, row.id, { status: "failed", errorCode: out.code, errorRetryAfter: out.retryAfter, retryInSeconds: null });
      return;
    }
    await triage(runId, row, out.value);
  }, [patch, triage]);

  const start = useCallback((files: File[], addCases: (fileNames: string[]) => string[]) => {
    const { taken, leftOut: extra } = takeBatch(files);
    if (taken.length === 0) return;
    run.current += 1;
    const runId = run.current;
    pausedRef.current = false;
    const caseIds = addCases(taken.map((f) => f.name));
    const fresh = taken.map((file, i) => newRow(file, i, caseIds[i]));
    setRows(fresh);
    setLeftOut(extra);
    setPaused(false);
    setRunning(true);
    void runLimited(fresh, CONCURRENCY, (row) => process(runId, row), () => run.current !== runId).finally(() => {
      if (run.current === runId) setRunning(false);
    });
  }, [process]);

  const retry = useCallback((id: string) => {
    const row = rows.find((r) => r.id === id);
    if (row) void process(run.current, row);
  }, [process, rows]);

  const clear = useCallback(() => {
    run.current += 1; // anything still reading is ignored when it finishes
    pausedRef.current = false;
    setRows([]);
    setLeftOut(0);
    setPaused(false);
    setRunning(false);
  }, []);

  const counts = useMemo(() => countRows(rows), [rows]);
  return { rows, counts, leftOut, paused, running, start, retry, clear };
}
