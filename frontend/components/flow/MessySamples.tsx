"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useT, type MessageKey } from "@/lib/i18n";
import { MESSY_SAMPLES, type MessySampleId } from "@/lib/messy";

const LABELS: Record<MessySampleId, MessageKey> = {
  collections: "upload.messy.collections",
  page2: "upload.messy.page2",
  accounts: "upload.messy.accounts",
};

/** "Try a messy sample": uploads one of three fictional messy documents through the normal reader. */
export function MessySamples({ onFile, disabled }: { onFile: (file: File) => void; disabled?: boolean }) {
  const t = useT();
  const [failed, setFailed] = useState(false);

  async function pick(image: string, id: string) {
    setFailed(false);
    try {
      const res = await fetch(image);
      if (!res.ok) throw new Error("sample missing");
      onFile(new File([await res.blob()], `messy-${id}.jpg`, { type: "image/jpeg" }));
    } catch {
      setFailed(true);
    }
  }

  return (
    <details className="messy-samples">
      <summary>{t("upload.messy.title")}</summary>
      <p className="hint">{t("upload.messy.hint")}</p>
      <div className="btn-row">
        {MESSY_SAMPLES.map((s) => (
          <Button key={s.id} variant="ghost" disabled={disabled} onClick={() => pick(s.image, s.id)}>
            {t(LABELS[s.id])}
          </Button>
        ))}
      </div>
      {failed && <p className="hint">{t("upload.sample_failed")}</p>}
    </details>
  );
}
