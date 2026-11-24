"use client";

import { useEffect, useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { compareEob, downloadInsuranceLetter } from "@/lib/api";
import { useI18n, type MessageKey } from "@/lib/i18n";
import type { ConfirmedBill, EobDocument, ReconciliationData } from "@/lib/types";

interface InsuranceReviewProps {
  bill: ConfirmedBill;
  eob: EobDocument;
  /** Static data for the /states gallery; skips the backend comparison. */
  initialData?: ReconciliationData;
  initialError?: boolean;
  initialLetterError?: boolean;
}

type State = { phase: "loading" } | { phase: "ready"; data: ReconciliationData } | { phase: "error" };

export function InsuranceReview({
  bill,
  eob,
  initialData,
  initialError = false,
  initialLetterError = false,
}: InsuranceReviewProps) {
  const { t, lang } = useI18n();
  const titleId = useId();
  const [state, setState] = useState<State>(
    initialError ? { phase: "error" } : initialData ? { phase: "ready", data: initialData } : { phase: "loading" },
  );
  const [letter, setLetter] = useState<"idle" | "working" | "failed">(initialLetterError ? "failed" : "idle");
  // "Try again" after a failed comparison bumps this, which runs the comparison again.
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (initialData || initialError) return;
    let live = true;
    compareEob(bill, eob).then(
      (data) => live && setState({ phase: "ready", data }),
      () => live && setState({ phase: "error" }),
    );
    return () => {
      live = false;
    };
  }, [bill, eob, initialData, initialError, attempt]);

  const claim = state.phase === "ready" && state.data.matched_claim_index !== null
    ? eob.claims[state.data.matched_claim_index] ?? null
    : null;

  async function getLetter(kind: "itemized_bill" | "billing_hold") {
    setLetter("working");
    try {
      await downloadInsuranceLetter({
        kind,
        lang: lang === "es" ? "es" : "en",
        hospital: bill.fields.hospital_name,
        account_number: bill.fields.account_number,
        service_date: bill.fields.service_date,
        bill_amount: bill.fields.amount_due,
        eob_patient_responsibility: claim?.patient_responsibility.value ?? "",
        claim_status: claim?.status ?? "unknown",
      });
      setLetter("idle");
    } catch {
      setLetter("failed");
    }
  }

  return (
    <section className="insurance-review" aria-labelledby={titleId}>
      <p className="feature-tag">{t("insurance.review_tag")}</p>
      <h2 id={titleId}>{t("insurance.review_title")}</h2>
      <p>{t("insurance.review_sub")}</p>
      {state.phase === "loading" && (
        <p className="status-line" role="status">
          <span className="pulse-dot" aria-hidden="true" />
          <span>{t("insurance.comparing")}</span>
        </p>
      )}
      {state.phase === "error" && (
        <StatusBanner
          variant="error"
          title={t("insurance.compare_error_title")}
          actions={
            !initialError && (
              <Button onClick={() => { setState({ phase: "loading" }); setAttempt((n) => n + 1); }}>
                {t("error.try_again")}
              </Button>
            )
          }
        >
          <p>{t("insurance.compare_error")}</p>
        </StatusBanner>
      )}
      {state.phase === "ready" && (
        <>
          {state.data.discrepancies.length === 0 ? (
            <StatusBanner variant="success">
              <p>{t("insurance.no_flags")}</p>
            </StatusBanner>
          ) : (
            <div className="insurance-flags">
              {state.data.discrepancies.map((item, index) => (
                <article className={`insurance-flag ${item.severity}`} key={`${item.code}-${index}`}>
                  <h3>{t(`insurance.flag.${item.code}` as MessageKey)}</h3>
                  <div className="insurance-sides">
                    <div><strong>{t("insurance.bill_says")}</strong><span>{item.bill_value}</span><small>{item.bill_source}</small></div>
                    <div><strong>{t("insurance.eob_says")}</strong><span>{item.eob_value}</span><small>{item.eob_source}</small></div>
                  </div>
                </article>
              ))}
            </div>
          )}
          <div className="call-script">
            <h3>{t("insurance.call_title")}</h3>
            <p>{t("insurance.call_script", { amount: bill.fields.amount_due, responsibility: claim?.patient_responsibility.value ?? t("insurance.unknown") })}</p>
          </div>
        </>
      )}
      <p className="disclaimer">{t("insurance.hold_note")}</p>
      <div className="btn-row">
        <Button variant="ghost" onClick={() => getLetter("itemized_bill")} disabled={letter === "working"}>{t("insurance.itemized_letter")}</Button>
        <Button variant="ghost" onClick={() => getLetter("billing_hold")} disabled={letter === "working"}>{t("insurance.hold_letter")}</Button>
      </div>
      {letter === "failed" && (
        <StatusBanner variant="error" title={t("insurance.letter_error_title")}>
          <p>{t("insurance.letter_error")}</p>
        </StatusBanner>
      )}
    </section>
  );
}
