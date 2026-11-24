"use client";

import { StatusBanner } from "@/components/ui/StatusBanner";
import { useT, type MessageKey } from "@/lib/i18n";
import type { InjectionScan } from "@/lib/types";

const TEXT: Record<InjectionWarningProps["kind"], { title: MessageKey; body: MessageKey }> = {
  policy: { title: "injection.policy_title", body: "injection.policy_body" },
  bill: { title: "injection.bill_title", body: "injection.bill_body" },
  insurance: { title: "injection.insurance_title", body: "injection.insurance_body" },
};

interface InjectionWarningProps {
  /** `injection` from POST /api/bill/read or /api/policy/read. Missing or null = nothing was found. */
  scan?: InjectionScan | null;
  kind: "policy" | "bill" | "insurance";
}

/**
 * S1: the document had text aimed at an AI (hidden text, or a line like "ignore your instructions").
 * The backend ignored it and sent every field to the patient; this says so in plain words.
 */
export function InjectionWarning({ scan, kind }: InjectionWarningProps) {
  const t = useT();
  if (!scan?.flagged) return null;
  const { title, body } = TEXT[kind];
  return (
    <StatusBanner variant="warning" title={t(title)}>
      <p>{t(body)}</p>
    </StatusBanner>
  );
}
