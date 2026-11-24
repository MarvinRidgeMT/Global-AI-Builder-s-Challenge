"use client";

import { StatusBanner } from "@/components/ui/StatusBanner";
import { useT } from "@/lib/i18n";
import { savedMessages, type Provenance } from "@/lib/provenance";

/**
 * Rubric R1 (honest demo): says out loud when a screen shows a saved result instead of a fresh AI read.
 * Driven only by the API's `source` / `cached` fields. A live answer, or one that didn't say, shows nothing.
 */
export function SavedResultsBadge({ provenance }: { provenance?: Provenance | null }) {
  const t = useT();
  const keys = savedMessages(provenance);
  if (keys.length === 0) return null;
  return (
    <div className="saved-badges" data-testid="saved-results-badge">
      {keys.map((key) => (
        <StatusBanner key={key} variant="info" size="compact">
          {t(key)}
        </StatusBanner>
      ))}
    </div>
  );
}
