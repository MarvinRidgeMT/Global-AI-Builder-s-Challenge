"use client";

import { useEffect, useRef, useState, type DragEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { useAiPaused } from "@/lib/hospitals";
import { useI18n, type MessageKey } from "@/lib/i18n";
import { checkPhoto, type PhotoCheck } from "@/lib/photoCheck";
import { DemoSampleButtons } from "./DemoTools";
import { AiPausedBanner, reasonsText } from "./ReadingBanners";
import { MessySamples } from "./MessySamples";
import { StepCard, StepHeading, type Entrance } from "./StepCard";

const MAX_BYTES = 15 * 1024 * 1024;
const TYPE_BY_EXTENSION: Record<string, string> = {
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  png: "image/png",
  heic: "image/heic",
  heif: "image/heif",
  pdf: "application/pdf",
};
const ALLOWED_TYPES = new Set(Object.values(TYPE_BY_EXTENSION));
export const ACCEPT = ".jpg,.jpeg,.png,.heic,.heif,.pdf,image/jpeg,image/png,image/heic,image/heif,application/pdf";
const SAMPLE_URL = "/samples/sample-bill.jpg";
/** Sample 2 (rubric R2): a different hospital (Marshfield, WI) than sample 1. Same bytes as sample_bills/bill_04. */
const SAMPLE_2_URL = "/samples/sample-bill-2.jpg";

/** Returns a file the backend will accept, or null. Checked here so a bad file never gets uploaded. */
export function acceptable(file: File): File | null {
  if (file.size === 0 || file.size > MAX_BYTES) return null;
  if (ALLOWED_TYPES.has(file.type)) return file;
  // Some browsers leave the type empty for HEIC. Go by the extension and label it for the backend.
  const type = TYPE_BY_EXTENSION[file.name.split(".").pop()?.toLowerCase() ?? ""];
  return type ? new File([file], file.name, { type }) : null;
}

interface UploadStepProps {
  entrance: Entrance;
  reduce: boolean;
  onFile: (file: File, eobFile: File | null) => void;
  onSampleInsurance?: () => void;
  onManual: () => void;
  /** Start with this message showing (the /states page). */
  initialError?: UploadError | null;
  navigator?: boolean;
  /** Show the "AI reading is paused" notice regardless of /api/config (the /states page). */
  forceAiPaused?: boolean;
  /** Navigator mode: open batch mode (several bills at once). */
  onBatch?: () => void;
  /** Start with this photo check showing (the /states page). */
  initialCheck?: PhotoCheck | null;
}

type UploadError = "upload.bad_file" | "upload.sample_failed";
const ERROR_TITLES: Record<UploadError, MessageKey> = {
  "upload.bad_file": "upload.bad_file_title",
  "upload.sample_failed": "upload.sample_failed_title",
};

export function UploadStep({
  entrance,
  reduce,
  onFile,
  onSampleInsurance = () => {},
  onManual,
  initialError = null,
  navigator = false,
  forceAiPaused = false,
  onBatch,
  initialCheck = null,
}: UploadStepProps) {
  const { t, lang } = useI18n();
  const aiPaused = useAiPaused() || forceAiPaused;
  const input = useRef<HTMLInputElement>(null);
  const eobInput = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [error, setError] = useState<UploadError | null>(initialError);
  const [loadingSample, setLoadingSample] = useState(false);
  const [billFile, setBillFile] = useState<File | null>(null);
  // In-browser photo check (same rules as the server): a poor photo gets "Retake?" before anything is sent.
  const [check, setCheck] = useState<PhotoCheck | "checking" | null>(initialCheck);
  const [useAnyway, setUseAnyway] = useState(false);
  const checkToken = useRef(0);
  const [eobFile, setEobFile] = useState<File | null>(null);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  function take(file: File | undefined, kind: "bill" | "eob" = "bill") {
    if (!file || loadingSample) return;
    const ok = acceptable(file);
    if (!ok) {
      setError("upload.bad_file");
      return;
    }
    setError(null);
    if (kind === "eob") {
      setEobFile(ok);
      return;
    }
    setBillFile(ok);
    setUseAnyway(false);
    setCheck("checking");
    checkToken.current += 1;
    const token = checkToken.current;
    void checkPhoto(ok).then((result) => {
      if (alive.current && token === checkToken.current) setCheck(result);
    });
  }

  const result = check !== null && check !== "checking" ? check : null;
  const poorPhoto = result !== null && result.checked && !result.ok && !useAnyway;

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setOver(false);
    take(e.dataTransfer.files[0]);
  }

  async function trySample(url = SAMPLE_URL, name = "sample-bill.jpg") {
    setLoadingSample(true);
    setError(null);
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error("sample missing");
      const blob = await res.blob();
      if (!alive.current) return;
      onFile(new File([blob], name, { type: "image/jpeg" }), null);
    } catch {
      if (!alive.current) return;
      setError("upload.sample_failed");
      setLoadingSample(false);
    }
  }

  return (
    <StepCard step={1} entrance={entrance} reduce={reduce}>
      <StepHeading>{t(navigator ? "navigator.upload_title" : "upload.title")}</StepHeading>
      <p className="sub">{t(navigator ? "navigator.upload_sub" : "upload.sub")}</p>
      {aiPaused && <AiPausedBanner />}

      <div className="optional-upload">
        <p className="mb-1 font-medium">{t("upload.eob_title")}</p>
        <p className="hint mt-0 mb-3">{t("upload.eob_sub")}</p>
        <Button variant="ghost" onClick={() => eobInput.current?.click()} disabled={loadingSample}>
          {eobFile ? t("upload.eob_selected", { name: eobFile.name }) : t("upload.eob_choose")}
        </Button>
        <input
          ref={eobInput}
          type="file"
          accept={ACCEPT}
          hidden
          tabIndex={-1}
          onChange={(e) => {
            take(e.target.files?.[0], "eob");
            e.target.value = "";
          }}
        />
      </div>

      <div
        className={over ? "drop over" : "drop"}
        onDragEnter={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
      >
        <svg
          width="44"
          height="44"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
        </svg>
        <p className="mt-1.5 mb-0 font-medium">{t("upload.drop")}</p>
        <p className="hint mt-0.5 mb-3">{t("upload.formats")}</p>
        <Button variant="ghost" onClick={() => input.current?.click()} disabled={loadingSample}>
          {t("upload.choose")}
        </Button>
        <input
          ref={input}
          type="file"
          accept={ACCEPT}
          hidden
          tabIndex={-1}
          onChange={(e) => {
            take(e.target.files?.[0], "bill");
            e.target.value = "";
          }}
        />
      </div>

      {check === "checking" && (
        <StatusBanner variant="info" size="compact">{t("upload.check_running")}</StatusBanner>
      )}
      {poorPhoto && result && (
        <StatusBanner
          variant="warning"
          title={t("reading.blurry_title", { reasons: reasonsText(result.reasons, t, lang) })}
          focusOnMount
          actions={
            <>
              <Button onClick={() => input.current?.click()}>{t("upload.check_retake")}</Button>
              <Button variant="ghost" onClick={() => setUseAnyway(true)}>{t("upload.check_use_anyway")}</Button>
            </>
          }
        >
          <p>{t("upload.check_body")}</p>
        </StatusBanner>
      )}
      {billFile && check !== "checking" && !poorPhoto && (
        <StatusBanner variant="success" size="compact">
          {t("upload.bill_selected", { name: billFile.name })}
        </StatusBanner>
      )}

      {error && (
        <StatusBanner key={error} variant="error" title={t(ERROR_TITLES[error])}>
          <p>{t(error)}</p>
        </StatusBanner>
      )}

      <div className="btn-row">
        <Button
          onClick={() => billFile && onFile(billFile, eobFile)}
          disabled={!billFile || loadingSample || check === "checking" || poorPhoto}
        >
          {t("upload.continue")}
        </Button>
        <Button variant="coral" onClick={() => trySample()} disabled={loadingSample}>
          {t("upload.sample")}
        </Button>
        <Button variant="coral" onClick={() => trySample(SAMPLE_2_URL, "sample-bill-2.jpg")} disabled={loadingSample}>
          {t("upload.sample_2")}
        </Button>
        <Button variant="coral" onClick={onSampleInsurance} disabled={loadingSample}>
          {t("upload.sample_insurance")}
        </Button>
        <Button variant="ghost" onClick={onManual} disabled={loadingSample}>
          {t("upload.manual")}
        </Button>
        {onBatch && (
          <Button variant="ghost" onClick={onBatch} disabled={loadingSample}>
            {t("batch.open")}
          </Button>
        )}
      </div>
      <MessySamples onFile={(f) => onFile(f, null)} disabled={loadingSample} />
      <DemoSampleButtons onTry={(url, name) => trySample(url, name)} disabled={loadingSample} />
      <p className="hint all-you-need">{t("footer.all_you_need")}</p>
    </StepCard>
  );
}
