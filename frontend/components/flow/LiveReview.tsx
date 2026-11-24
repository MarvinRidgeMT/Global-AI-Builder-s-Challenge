"use client";

import { useEffect, useId, useState, type ReactNode } from "react";
import { ClipboardCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { getPolicyPage, type PolicyPage } from "@/lib/extras";
import { GROUNDED_FIELDS, type GroundedName } from "@/lib/grounded";
import { findHandCheck, handCheckMessage, type HandCheckEntry } from "@/lib/handCheck";
import { useT, type MessageKey } from "@/lib/i18n";
import type { PolicyReadData } from "@/lib/types";

const CORAL = "#ff6b4a";
const HAND_CHECK_URL = "/hand_check.json";

const LABELS: Record<GroundedName, MessageKey> = {
  free_care: "live.field.free_care",
  discount: "live.field.discount",
  asset_test: "live.field.asset_test",
  residency: "live.field.residency",
  application_window: "live.field.application_window",
};

interface LiveReviewProps {
  data: PolicyReadData;
  /** The pasted link, when there was one: the hand-check chip is keyed by it. */
  policyUrl: string | null;
  hospital: string;
  /** The extracted rules (quotes, confidence, "needs checking"), shown on the right. */
  children: ReactNode;
  /** Skip fetching (the /states page): show this page and hand-check entry directly. */
  initialPage?: PolicyPage | null;
  initialHandCheck?: HandCheckEntry | null;
}

/**
 * Split-screen review for a policy read live (rubric R2): left, the hospital's own PDF page with the reader's
 * quote boxed (from /api/policy/page, kept in server memory for this visit only); right, what it found.
 * Plain code draws the boxes; nothing is boxed when the exact sentence isn't on the page.
 */
export function LiveReview({ data, policyUrl, hospital, children, initialPage, initialHandCheck }: LiveReviewProps) {
  const t = useT();
  const titleId = useId();
  const quoted = GROUNDED_FIELDS.filter((n) => data.grounded[n].source_quote.trim() && typeof data.grounded[n].page === "number");
  const [field, setField] = useState<GroundedName | null>(quoted[0] ?? null);

  return (
    <section className="live-review" aria-labelledby={titleId}>
      <div className="lr-head">
        <h2 id={titleId}>{t("live.review_title")}</h2>
        <HandCheckChip policyUrl={policyUrl} initial={initialHandCheck} />
      </div>
      <p className="hint mt-0">{t("live.review_sub")}</p>
      <div className="lr-grid">
        <div className="lr-page">
          {quoted.length > 0 && (
            <div className="lr-pick" role="group" aria-label={t("live.review_pick")}>
              {quoted.map((n) => (
                <Button
                  key={n}
                  variant={field === n ? "default" : "ghost"}
                  aria-pressed={field === n}
                  className="min-h-10 px-4 py-2 text-[15px]"
                  onClick={() => setField(n)}
                >
                  {t(LABELS[n])}
                </Button>
              ))}
            </div>
          )}
          {field ? (
            <PagePane
              key={field}
              slug={data.slug}
              page={data.grounded[field].page as number}
              quote={data.grounded[field].source_quote}
              hospital={hospital}
              initial={field === quoted[0] ? initialPage : undefined}
            />
          ) : (
            <NoPage />
          )}
        </div>
        <div className="lr-rules">{children}</div>
      </div>
    </section>
  );
}

function NoPage() {
  const t = useT();
  return (
    <StatusBanner variant="info" title={t("live.review_no_page_title")}>
      <p>{t("live.review_no_page")}</p>
    </StatusBanner>
  );
}

type Load = { phase: "loading" } | { phase: "ready"; data: PolicyPage } | { phase: "failed" };

function PagePane({ slug, page, quote, hospital, initial }: {
  slug: string;
  page: number;
  quote: string;
  hospital: string;
  initial?: PolicyPage | null;
}) {
  const t = useT();
  const [load, setLoad] = useState<Load>(initial ? { phase: "ready", data: initial } : { phase: "loading" });

  useEffect(() => {
    if (initial) return;
    let live = true;
    getPolicyPage(slug, page, quote).then(
      (data) => live && setLoad({ phase: "ready", data }),
      () => live && setLoad({ phase: "failed" }),
    );
    return () => {
      live = false;
    };
  }, [slug, page, quote, initial]);

  if (load.phase === "failed") return <NoPage />;
  if (load.phase === "loading") {
    return (
      <p className="status-line" role="status">
        <span className="pulse-dot" aria-hidden="true" />
        <span>{t("live.review_loading")}</span>
      </p>
    );
  }
  const { data } = load;
  return (
    <figure className="lr-figure">
      <div className="lr-frame">
        <div className="lr-sheet">
          {/* eslint-disable-next-line @next/next/no-img-element -- a data URL rendered by our backend */}
          <img src={data.image} width={data.width} height={data.height} alt={t("live.review_alt", { page: data.page, hospital })} />
          {data.found && (
            <svg viewBox={`0 0 ${data.width} ${data.height}`} preserveAspectRatio="none" aria-hidden="true">
              {data.boxes.map((b, i) => (
                <rect
                  key={i}
                  x={b.x0}
                  y={b.y0}
                  width={b.x1 - b.x0}
                  height={b.y1 - b.y0}
                  rx={4}
                  fill="rgba(255,107,74,0.12)"
                  stroke={CORAL}
                  strokeWidth={3}
                  vectorEffect="non-scaling-stroke"
                />
              ))}
            </svg>
          )}
        </div>
      </div>
      <figcaption className="receipt-note">
        <span role="status">
          {data.found ? t("live.review_found", { page: data.page }) : t("live.review_not_found", { page: data.page })}
        </span>
      </figcaption>
    </figure>
  );
}

type Check = { phase: "loading" } | { phase: "ready"; entry: HandCheckEntry | null };

/** "Hand-checked by the team: x/n ✓", or "not yet checked" (also for a policy the team never listed or an upload). */
function HandCheckChip({ policyUrl, initial }: { policyUrl: string | null; initial?: HandCheckEntry | null }) {
  const t = useT();
  const [check, setCheck] = useState<Check>(
    initial !== undefined ? { phase: "ready", entry: initial } : policyUrl ? { phase: "loading" } : { phase: "ready", entry: null },
  );

  useEffect(() => {
    if (initial !== undefined || !policyUrl) return;
    let live = true;
    fetch(HAND_CHECK_URL)
      .then((res) => (res.ok ? res.json() : null))
      .then(
        (json: unknown) => live && setCheck({ phase: "ready", entry: findHandCheck(json, policyUrl) }),
        () => live && setCheck({ phase: "ready", entry: null }),
      );
    return () => {
      live = false;
    };
  }, [policyUrl, initial]);

  if (check.phase !== "ready") return null;
  const message = check.entry ? handCheckMessage(check.entry) : { key: "live.hand_check_none" as const, vars: {} };
  return (
    <span className="badge" data-tone={message.key === "live.hand_check_none" ? undefined : "ok"} data-testid="hand-check-chip">
      <ClipboardCheck size={14} aria-hidden="true" />
      {t(message.key, message.vars)}
    </span>
  );
}
