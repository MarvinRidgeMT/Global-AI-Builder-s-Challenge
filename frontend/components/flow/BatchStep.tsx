"use client";

import { useEffect, useRef, useState, type DragEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import type { BatchCounts, BatchRow } from "@/lib/batch";
import type { Deadline } from "@/lib/deadline";
import { ApiError, markSiteSample } from "@/lib/api";
import { apiErrorText } from "@/lib/errorText";
import { isFileProblem } from "@/lib/errors";
import { useI18n, type Lang, type MessageKey, type Translate } from "@/lib/i18n";
import type { NavigatorCase } from "@/lib/navigator";
import { NavigatorPanel } from "./NavigatorPanel";
import { StepCard, StepHeading, type Entrance } from "./StepCard";

const ACCEPT = ".jpg,.jpeg,.png,.heic,.heif,.pdf,image/jpeg,image/png,image/heic,image/heif,application/pdf";
/** Eight of the fictional sample bills (sample_bills/), served from public/samples/batch. */
export const SAMPLE_BATCH = [
  "bill_01_clean.jpg",
  "bill_02_text.pdf",
  "bill_03_angled.jpg",
  "bill_04_angled_blur.jpg",
  "bill_05_crumpled.jpg",
  "bill_06_crumpled.jpg",
  "bill_07_dim.jpg",
  "bill_08_dim_angled.jpg",
] as const;

interface BatchStepProps {
  entrance: Entrance;
  reduce: boolean;
  rows: BatchRow[];
  counts: BatchCounts;
  leftOut: number;
  paused: boolean;
  running: boolean;
  cases: NavigatorCase[];
  onFiles: (files: File[]) => void;
  onReview: (row: BatchRow) => void;
  onRetry: (id: string) => void;
  onClear: () => void;
  onBack: () => void;
  onDownloaded: (ids: string[]) => void;
}

const LOCALE: Record<Lang, string> = { en: "en-US", es: "es-US", vi: "vi-VN", "zh-CN": "zh-CN", tl: "fil-PH" };

function deadlineText(d: Deadline | null, t: Translate, lang: Lang): string {
  if (!d) return t("batch.deadline.unknown");
  const date = d.date?.toLocaleDateString(LOCALE[lang], { timeZone: "UTC", month: "short", day: "numeric", year: "numeric" }) ?? "";
  if (d.daysLeft !== null && d.daysLeft < 0) return t("batch.deadline.passed", { date });
  if (d.kind === "from_service") return t("batch.deadline.by", { date });
  if (d.kind === "at_least") return t("batch.deadline.at_least", { date });
  if (d.kind === "no_date") return t("batch.deadline.days", { days: d.days ?? 0 });
  return t("batch.deadline.none");
}

function insuredText(value: boolean | null, matched: boolean, t: Translate): string {
  if (!matched) return t("batch.deadline.unknown");
  if (value === true) return t("batch.insured.yes");
  if (value === false) return t("batch.insured.no");
  return t("batch.insured.not_stated");
}

function rowError(row: BatchRow, t: Translate): string {
  if (row.status === "paused") return t("batch.row_paused");
  // The same wording as every other screen (lib/errorText.ts), including "try again in N minutes" on a 429.
  return apiErrorText(new ApiError(row.errorCode ? "rejected" : "unavailable", null, "", row.errorCode, row.errorRetryAfter), t);
}

export function BatchStep(props: BatchStepProps) {
  const { entrance, reduce, rows, counts, leftOut, paused, running, cases, onFiles, onReview, onRetry, onClear, onBack, onDownloaded } = props;
  const { t, lang } = useI18n();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [sampleState, setSampleState] = useState<"idle" | "loading" | "failed">("idle");
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  async function trySamples() {
    setSampleState("loading");
    try {
      const files = await Promise.all(SAMPLE_BATCH.map(async (name) => {
        const res = await fetch(`/samples/batch/${name}`);
        if (!res.ok) throw new Error("sample missing");
        const type = name.endsWith(".pdf") ? "application/pdf" : "image/jpeg";
        return markSiteSample(new File([await res.blob()], name, { type }));
      }));
      if (!alive.current) return;
      setSampleState("idle");
      onFiles(files);
    } catch {
      if (alive.current) setSampleState("failed");
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setOver(false);
    onFiles(Array.from(e.dataTransfer.files));
  }

  const caseById = new Map(cases.map((c) => [c.id, c]));
  const batchCases = cases.filter((c) => rows.some((r) => r.caseId === c.id));

  return (
    <StepCard step={1} entrance={entrance} reduce={reduce}>
      <StepHeading>{t("batch.title")}</StepHeading>
      <p className="sub">{t("batch.sub")}</p>
      <StatusBanner variant="info" size="compact">{t("batch.memory_note")}</StatusBanner>

      {rows.length === 0 && (
        <div
          className={over ? "drop over" : "drop"}
          onDragEnter={(e) => { e.preventDefault(); setOver(true); }}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={onDrop}
        >
          <p className="mt-1.5 mb-0 font-medium">{t("batch.drop")}</p>
          <p className="hint mt-0.5 mb-3">{t("batch.formats")}</p>
          <div className="btn-row">
            <Button variant="ghost" onClick={() => input.current?.click()} disabled={sampleState === "loading"}>
              {t("batch.choose")}
            </Button>
            <Button variant="coral" onClick={trySamples} disabled={sampleState === "loading"}>
              {sampleState === "loading" ? t("batch.sample_loading") : t("batch.try_sample")}
            </Button>
          </div>
          <input
            ref={input}
            type="file"
            accept={ACCEPT}
            multiple
            hidden
            tabIndex={-1}
            onChange={(e) => {
              onFiles(Array.from(e.target.files ?? []));
              e.target.value = "";
            }}
          />
        </div>
      )}

      {sampleState === "failed" && (
        <StatusBanner variant="error" title={t("upload.sample_failed_title")}>
          <p>{t("upload.sample_failed")}</p>
        </StatusBanner>
      )}
      {leftOut > 0 && (
        <StatusBanner variant="warning" title={t("batch.too_many_title")}>
          <p>{t("batch.too_many", { n: leftOut })}</p>
        </StatusBanner>
      )}
      {paused && (
        <StatusBanner variant="warning" title={t("batch.paused_title")}>
          <p>{t("batch.paused")}</p>
        </StatusBanner>
      )}

      {rows.length > 0 && (
        <>
          {running ? (
            <StatusBanner variant="info" size="compact">{t("batch.progress", { done: counts.done, total: counts.total })}</StatusBanner>
          ) : (
            <StatusBanner variant={counts.failed ? "warning" : "success"} size="compact">
              {t(counts.failed ? "batch.done_some_failed" : "batch.done", { ready: counts.ready, failed: counts.failed, total: counts.total })}
            </StatusBanner>
          )}
          <div className="batch-table-wrap">
            <table className="batch-table" role="table">
              <caption className="sr-only">{t("batch.caption")}</caption>
              <thead role="rowgroup">
                <tr role="row">
                  <th scope="col" role="columnheader">{t("batch.col.bill")}</th>
                  <th scope="col" role="columnheader">{t("batch.col.hospital")}</th>
                  <th scope="col" role="columnheader">{t("batch.col.deadline")}</th>
                  <th scope="col" role="columnheader">{t("batch.col.confirm")}</th>
                  <th scope="col" role="columnheader">{t("batch.col.insured")}</th>
                  <th scope="col" role="columnheader">{t("batch.col.result")}</th>
                  <th scope="col" role="columnheader"><span className="sr-only">{t("batch.col.action")}</span></th>
                </tr>
              </thead>
              <tbody role="rowgroup">
                {rows.map((row) => {
                  const done = row.status === "ready";
                  const failed = row.status === "failed" || row.status === "paused";
                  const result = caseById.get(row.caseId)?.result;
                  return (
                    <tr key={row.id} role="row" className={`batch-row batch-${row.status}`}>
                      <th scope="row" role="rowheader" data-label={t("batch.col.bill")}>
                        <span className="batch-file">{row.fileName}</span>
                        <span className="navigator-status">
                          {row.status === "retrying"
                            ? t("batch.status.retrying", { s: row.retryInSeconds ?? 0 })
                            : t(`batch.status.${row.status}` as MessageKey)}
                        </span>
                        {failed && <StatusBanner variant="error" size="compact">{rowError(row, t)}</StatusBanner>}
                      </th>
                      <td role="cell" data-label={t("batch.col.hospital")}>
                        {done ? (row.hospital?.name ?? t("batch.not_matched")) : "—"}
                      </td>
                      <td role="cell" data-label={t("batch.col.deadline")}>
                        {done ? deadlineText(row.deadline, t, lang) : "—"}
                      </td>
                      <td role="cell" data-label={t("batch.col.confirm")}>
                        {done
                          ? row.toConfirm.length
                            ? row.toConfirm.map((f) => t(`field.${f}` as MessageKey)).join(", ")
                            : t("batch.confirm_none")
                          : "—"}
                      </td>
                      <td role="cell" data-label={t("batch.col.insured")}>
                        {done ? insuredText(row.insuredCanApply, row.hospital !== null, t) : "—"}
                      </td>
                      <td role="cell" data-label={t("batch.col.result")}>
                        {result || (done || failed ? t("batch.result_pending") : "—")}
                      </td>
                      <td role="cell" data-label={t("batch.col.action")} className="batch-actions">
                        {(done || failed) && (
                          <Button
                            variant={done ? "default" : "ghost"}
                            onClick={() => onReview(row)}
                            aria-label={t(done ? "batch.review_label" : "batch.manual_label", { name: row.fileName })}
                          >
                            {t(done ? "batch.review" : "batch.manual")}
                          </Button>
                        )}
                        {row.status === "failed" && !isFileProblem(row.errorCode) && (
                          <Button
                            variant="ghost"
                            onClick={() => onRetry(row.id)}
                            aria-label={t("batch.retry_label", { name: row.fileName })}
                          >
                            {t("batch.retry")}
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <NavigatorPanel cases={batchCases} onDownloaded={onDownloaded} />
          <div className="btn-row">
            <Button variant="ghost" onClick={onClear}>{t("batch.clear")}</Button>
          </div>
        </>
      )}

      <div className="btn-row">
        <Button variant="ghost" onClick={onBack}>{t("batch.back")}</Button>
      </div>
    </StepCard>
  );
}
