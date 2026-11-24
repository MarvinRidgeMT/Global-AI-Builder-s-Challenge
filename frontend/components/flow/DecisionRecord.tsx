"use client";

import { useT } from "@/lib/i18n";
import { buildDecisionRecord, downloadDecisionRecord, ruleSentence } from "@/lib/decisionRecord";
import type { ConfirmedBill, Decision } from "@/lib/types";

interface DecisionRecordLinkProps {
  decision: Decision;
  bill: ConfirmedBill;
  household: number;
  income: number;
  /** Show the coded rule as a line above the link (off when the evidence map shows it instead). */
  showRule?: boolean;
}

/** "Download decision record": the browser builds the JSON from this result. Nothing is sent or saved. */
export function DecisionRecordLink({ decision, bill, household, income, showRule = true }: DecisionRecordLinkProps) {
  const t = useT();
  const download = () =>
    downloadDecisionRecord(
      buildDecisionRecord({ decision, bill, household, income, state: decision.inputs.state }),
    );
  return (
    <div className="decision-record">
      {showRule && (
        <p className="decision-rule">
          <span className="decision-rule-label">{t("decision.title")}: </span>
          <span>{ruleSentence(decision.rule, decision.status, t)}</span>
        </p>
      )}
      <p className="appeal-line">
        <button type="button" className="text-link link-button" onClick={download} aria-describedby="decision-record-note">
          {t("decision.download")}
        </button>
      </p>
      <p id="decision-record-note" className="decision-record-note">
        {t("decision.download_note")}
      </p>
    </div>
  );
}
