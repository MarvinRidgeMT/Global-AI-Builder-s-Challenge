"use client";

import { StatusBanner } from "@/components/ui/StatusBanner";
import { useT } from "@/lib/i18n";
import type { InjectionScan } from "@/lib/types";

interface InjectionWarningProps {
  /** `injection` from POST /api/bill/read or /api/policy/read. Missing or null = nothing was found. */
  scan?: InjectionScan | null;
  kind: "policy" | "bill";
}

/**
 * S1: the document had text aimed at an AI (hidden text, or a line like "ignore your instructions").
 * The backend ignored it and sent every field to the patient; this says so in plain words.
 */
export function InjectionWarning({ scan, kind }: InjectionWarningProps) {
  const t = useT();
  if (!scan?.flagged) return null;
  return (
    <StatusBanner
      variant="warning"
      title={kind === "policy" ? t("injection.policy_title") : t("injection.bill_title")}
    >
      <p>{kind === "policy" ? t("injection.policy_body") : t("injection.bill_body")}</p>
    </StatusBanner>
  );
}
