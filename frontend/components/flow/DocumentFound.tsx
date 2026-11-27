"use client";

import { useId, useRef, useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { formatCents } from "@/lib/format";
import { useI18n, type MessageKey, type Translate } from "@/lib/i18n";
import {
  applyAccount,
  applyAmount,
  foundPlan,
  type BillTriage,
  type FoundButton,
  type TriageAccount,
} from "@/lib/triage";
import type { BillReadData } from "@/lib/types";
import { ACCEPT, acceptable } from "./UploadStep";

export const MAX_PAGES = 4;

interface DocumentFoundProps {
  data: BillReadData;
  triage: BillTriage;
  /** Pages already sent (photos or PDFs), so "add a page" never goes past MAX_PAGES. */
  pagesSoFar: number;
  /** Go on to the usual check, with the patient's choice applied (account or amount). */
  onContinue: (data: BillReadData) => void;
  onRetake: () => void;
  /** The manual form, prefilled with everything read so far. */
  onManual: () => void;
  onAddPages: (files: File[]) => void;
}

const money = (cents: number | null | undefined): string | null => (typeof cents === "number" ? formatCents(cents) : null);

/** Every value the copy can mention, from the backend's triage params. */
function vars(triage: BillTriage, t: Translate): Record<string, string | number> {
  const p = triage.params;
  const missing = p.missing_pages ?? [];
  return {
    sender: p.sender ?? "",
    total: p.total_pages ?? "",
    missing: missing.join(", "),
    page: missing[0] ?? "",
    count: p.accounts?.length ?? 0,
    agency: p.agency ?? t("found.agency_unknown"),
    hospital: p.original_hospital ?? "",
    monthly: money(p.monthly_payment_cents) ?? t("found.monthly_unknown"),
    due: money(p.amount_due_cents) ?? "",
    balance: money(p.account_balance_cents) ?? "",
    quote: p.amount_quote ?? "",
  };
}

function Choices<T>({ legend, options, value, onChange, label }: {
  legend: string;
  options: T[];
  value: number | null;
  onChange: (i: number) => void;
  label: (o: T) => ReactNode;
}) {
  const id = useId();
  return (
    <fieldset className="found-choices">
      <legend className="q-label">{legend}</legend>
      <div className="choice-row choice-col">
        {options.map((o, i) => (
          <label key={i} className="choice" htmlFor={`${id}-${i}`}>
            <input id={`${id}-${i}`} type="radio" name={id} checked={value === i} onChange={() => onChange(i)} />
            <span>{label(o)}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/**
 * "Here's what we found": what kind of document this is, in one or two plain sentences, the ways forward, and what
 * happens next. The backend's plain-code triage picked the case; the patient always decides (every screen can go on
 * as a hospital bill, retake, or type the details with everything read so far kept).
 */
export function DocumentFound({ data, triage, pagesSoFar, onContinue, onRetake, onManual, onAddPages }: DocumentFoundProps) {
  const { t } = useI18n();
  const plan = foundPlan(triage);
  const input = useRef<HTMLInputElement>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [problem, setProblem] = useState<MessageKey | null>(null);
  if (!plan) return null;

  const v = vars(triage, t);
  const accounts: TriageAccount[] = triage.params.accounts ?? [];
  const amounts =
    triage.action === "confirm_amount"
      ? [
          { cents: triage.params.amount_due_cents, key: "found.amount_due_now" as const },
          { cents: triage.params.account_balance_cents, key: "found.amount_balance" as const },
        ].filter((a): a is { cents: number; key: "found.amount_due_now" | "found.amount_balance" } => typeof a.cents === "number")
      : [];

  function next() {
    if (triage.action === "pick_account") {
      if (picked === null || !accounts[picked]) return setProblem("found.pick_first");
      return onContinue(applyAccount(data, accounts[picked]));
    }
    if (triage.action === "confirm_amount") {
      if (picked === null || !amounts[picked]) return setProblem("found.pick_first");
      return onContinue(applyAmount(data, amounts[picked].cents, formatCents(amounts[picked].cents)));
    }
    onContinue(data);
  }

  function addPages(files: FileList | null) {
    const ok = Array.from(files ?? []).map(acceptable).filter((f): f is File => f !== null);
    if (ok.length === 0) return setProblem("upload.bad_file");
    if (pagesSoFar + ok.length > MAX_PAGES) return setProblem("found.too_many_pages");
    setProblem(null);
    onAddPages(ok);
  }

  const handlers: Record<FoundButton, () => void> = {
    add_page: () => input.current?.click(),
    retake: onRetake,
    manual: onManual,
    continue: next,
    continue_anyway: next,
    continue_without: next,
  };
  const buttons = plan.buttons.filter((b) => b !== "add_page" || pagesSoFar < MAX_PAGES);

  return (
    <StatusBanner
      variant={plan.variant}
      focusOnMount
      actions={buttons.map((b, i) => (
        <Button key={b} variant={i === 0 ? "default" : "ghost"} onClick={handlers[b]}>
          {t(`found.btn.${b}` as MessageKey, { page: v.page || 2 })}
        </Button>
      ))}
    >
      <p>{t(plan.body as MessageKey, v)}</p>
      {triage.notes.map((note) => (
        <p key={note} className="found-note">
          {t(`found.note.${note}` as MessageKey, v)}
        </p>
      ))}
      {accounts.length > 1 && triage.action === "pick_account" && (
        <Choices
          legend={t("found.accounts_label")}
          options={accounts}
          value={picked}
          onChange={(i) => {
            setPicked(i);
            setProblem(null);
          }}
          label={(a) =>
            t("found.account_row", {
              account: a.account_number ?? "?",
              date: a.service_date ?? t("found.date_unknown"),
              amount: money(a.amount_cents) ?? a.amount ?? "?",
            })
          }
        />
      )}
      {amounts.length > 1 && (
        <Choices
          legend={t("found.amounts_label")}
          options={amounts}
          value={picked}
          onChange={(i) => {
            setPicked(i);
            setProblem(null);
          }}
          label={(a) => t(a.key, { amount: formatCents(a.cents) })}
        />
      )}
      <p className="found-next">{t(plan.next as MessageKey)}</p>
      {problem && (
        <StatusBanner variant="error" size="compact">
          {t(problem)}
        </StatusBanner>
      )}
      <input
        ref={input}
        type="file"
        accept={ACCEPT}
        multiple
        hidden
        tabIndex={-1}
        aria-label={t("found.add_page_input")}
        onChange={(e) => {
          addPages(e.target.files);
          e.target.value = "";
        }}
      />
    </StatusBanner>
  );
}
