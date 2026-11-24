"use client";

import { StatusBanner } from "@/components/ui/StatusBanner";
import { useI18n } from "@/lib/i18n";

export function TranslationNotice() {
  const { t, machineTranslated } = useI18n();
  if (!machineTranslated) return null;
  return (
    <StatusBanner variant="warning" className="translation-notice" title={t("language.ai_notice")}>
      <p>{t("language.letters_notice")}</p>
      <p>{t("language.official_notice")}</p>
    </StatusBanner>
  );
}
