"use client";

import { useSyncExternalStore } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { BLURRY_SAMPLE, currentSimulation, DEMO_TRIGGERS } from "@/lib/demoTriggers";
import { useT } from "@/lib/i18n";

// Rubric R3: failure screens shown on camera through the REAL code paths. Nothing here renders unless the
// build has NEXT_PUBLIC_DEMO_TRIGGERS=1, so production never shows it.

interface DemoSampleButtonsProps {
  /** Fetch a sample from /public and send it through the normal upload path. */
  onTry: (url: string, name: string) => void;
  disabled: boolean;
  /** Show the box even without the env flag (the /states page). */
  force?: boolean;
}

/** "Try a blurry photo": the real eval fixture (bill_12_very_blurry.jpg) goes to the real bill reader and photo check. */
export function DemoSampleButtons({ onTry, disabled, force = false }: DemoSampleButtonsProps) {
  const t = useT();
  if (!DEMO_TRIGGERS && !force) return null;
  return (
    <div className="demo-tools" data-testid="demo-tools">
      <StatusBanner
        variant="info"
        title={t("demo.tools_title")}
        actions={
          <Button variant="ghost" onClick={() => onTry(BLURRY_SAMPLE.url, BLURRY_SAMPLE.name)} disabled={disabled}>
            {t("demo.blurry")}
          </Button>
        }
      >
        <p>{t("demo.tools_body")}</p>
      </StatusBanner>
    </div>
  );
}

const noSubscribe = () => () => {};

/** While ?simulate=ai_down is on (demo builds only), say so plainly at the top of every step. */
export function SimulationNotice({ force = false }: { force?: boolean }) {
  const t = useT();
  const simulation = useSyncExternalStore(noSubscribe, currentSimulation, () => null);
  if (simulation !== "ai_down" && !force) return null;
  return (
    <div className="simulation-notice">
      <StatusBanner variant="warning" title={t("demo.ai_down_title")}>
        <p>{t("demo.ai_down_body")}</p>
      </StatusBanner>
    </div>
  );
}
