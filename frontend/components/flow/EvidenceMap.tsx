"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { CircleCheck, TriangleAlert, UserCheck } from "lucide-react";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { isIrsEstimate } from "@/lib/api";
import { ruleSentence } from "@/lib/decisionRecord";
import { getPolicyPage, type PolicyPage } from "@/lib/extras";
import { useI18n, type MessageKey, type Translate } from "@/lib/i18n";
import type { ConfirmedBill, Decision, EligibilityData, EligibilityStatus, EobDocument } from "@/lib/types";
import { ReceiptPanel } from "./PolicyReceipt";

/** S1's hidden-instruction scan of the policy (`injection` on the policy payload; null for saved policies). */
export interface InjectionFlag {
  flagged: boolean;
  reasons: string[];
  spans?: unknown[];
  /** S1 sends {reason, page, text} objects here; the map only needs `flagged`. */
  notes?: unknown[];
}

/** Who stands behind a step. Never "verified" for something only the patient confirmed. */
export type CheckedBy = "code" | "you" | "needs_checking";

const RESULT_TITLES: Record<EligibilityStatus, MessageKey> = {
  likely_free: "result.title.likely_free",
  likely_discounted: "result.title.likely_discounted",
  probably_not_eligible: "result.title.probably_not_eligible",
  cannot_determine: "result.title.cannot_determine",
};
const QUOTE_PREVIEW_CHARS = 110;

interface EvidenceMapProps {
  data: EligibilityData;
  decision: Decision;
  bill: ConfirmedBill;
  household: number;
  income: number;
  reduce: boolean;
  /** Insurance mode: the statement the patient confirmed. */
  eob?: EobDocument | null;
  /** S1: when the policy had text that looks like instructions to an AI, the policy step warns. */
  injection?: InjectionFlag | null;
  /** Read during this visit (no saved page image to show). */
  sessionPolicy: boolean;
  /** Shown under the steps, e.g. the "Download decision record" link. */
  footer?: ReactNode;
}

/**
 * U1: one picture from the bill to the result. A real ordered list; each step is a disclosure button with a label
 * saying who checked it ("checked by code" or "you confirmed"). Stacks vertically at every width.
 */
export function EvidenceMap({
  data,
  decision,
  bill,
  household,
  income,
  reduce,
  eob,
  injection,
  sessionPolicy,
  footer,
}: EvidenceMapProps) {
  const { t, lang } = useI18n();
  const titleId = useId();
  const money = new Intl.NumberFormat(lang === "es" ? "es-US" : "en-US", { style: "currency", currency: "USD",
    maximumFractionDigits: 0 });
  const manual = decision.policy.slug.startsWith("live-manual-");
  const flagged = injection?.flagged === true;
  const quote = data.evidence.quote.trim();
  const quoteChecked = data.evidence.verified === true && !flagged;
  const policyCheckedBy: CheckedBy = manual ? "you" : quoteChecked ? "code" : "needs_checking";
  const hospital = data.hospital_name || bill.hospital.name;

  return (
    <section className="evidence-map" aria-labelledby={titleId}>
      <h2 id={titleId}>{t("evidence.title")}</h2>
      <p className="evidence-sub">{t("evidence.sub")}</p>
      <ol className="evidence-steps">
        <Step
          title={t("evidence.bill.title")}
          summary={bill.fields.amount_due
            ? t("evidence.bill.summary", { amount: bill.fields.amount_due, hospital: bill.fields.hospital_name || hospital })
            : t("evidence.bill.summary_no_amount", { hospital: bill.fields.hospital_name || hospital })}
          checkedBy="you"
        >
          <dl className="evidence-facts">
            {(["hospital_name", "amount_due", "service_date"] as const).map((name) =>
              bill.fields[name] ? (
                <div key={name}>
                  <dt>{t(`field.${name}` as MessageKey)}</dt>
                  <dd>{bill.fields[name]}</dd>
                </div>
              ) : null,
            )}
          </dl>
          <p className="evidence-who">{t("evidence.you_confirmed_detail")}</p>
        </Step>

        {eob && (
          <Step
            title={t("evidence.insurance.title")}
            summary={eob.plan_name.value || t("evidence.insurance.summary_no_plan")}
            checkedBy="you"
          >
            <p>{t("evidence.insurance.detail", { n: eob.claims.length })}</p>
            <p className="evidence-who">{t("evidence.you_confirmed_detail")}</p>
          </Step>
        )}

        <Step
          title={t("evidence.household.title")}
          summary={t(household === 1 ? "evidence.household.summary_one" : "evidence.household.summary_other", {
            n: household,
            income: money.format(income),
          })}
          checkedBy="you"
        >
          <p>{t("evidence.household.detail", { pct: decision.rule.percent_text, year: decision.versions.fpl_year })}</p>
          <p className="evidence-who">{t("evidence.you_confirmed_detail")}</p>
        </Step>

        <Step
          title={t(isIrsEstimate(bill.hospital.slug) ? "evidence.policy.title_irs" : "evidence.policy.title", { hospital })}
          summary={quote ? `“${preview(quote)}”` : t("result.no_quote")}
          summaryLang="en"
          checkedBy={policyCheckedBy}
        >
          {flagged && (
            <StatusBanner variant="warning" title={t("evidence.injection_title")}>
              <p>{t("evidence.injection_body")}</p>
            </StatusBanner>
          )}
          {quote && (
            <blockquote className="evidence-quote" lang="en">
              {quote}
              {typeof data.evidence.page === "number" && <footer>{t("evidence.policy.page", { page: data.evidence.page })}</footer>}
            </blockquote>
          )}
          <p className="evidence-who">
            {manual
              ? t("evidence.policy.manual")
              : quoteChecked
                ? t("evidence.policy.found")
                : t("evidence.policy.not_found")}
          </p>
          {quote && typeof data.evidence.page === "number" && !sessionPolicy && (
            <PolicyPageImage slug={decision.policy.slug} page={data.evidence.page} quote={quote} hospital={hospital}
              reduce={reduce} />
          )}
        </Step>

        <Step title={t("evidence.rule.title")} summary={ruleSentence(decision.rule, decision.status, t)} checkedBy="code">
          <ul className="evidence-tiers">
            {decision.tiers_checked.map((tier) => (
              <li key={tier.tier_id}>{tierLine(tier.type, tier.threshold_percent, tier.income_qualifies, t)}</li>
            ))}
          </ul>
          <p className="evidence-who">{t("evidence.rule.detail", { year: decision.versions.fpl_year })}</p>
        </Step>

        <Step title={t("evidence.result.title")} summary={t(RESULT_TITLES[data.status])} checkedBy="code" last>
          <p>{t("result.fine")}</p>
        </Step>
      </ol>
      {footer}
    </section>
  );
}

function preview(quote: string): string {
  return quote.length > QUOTE_PREVIEW_CHARS ? `${quote.slice(0, QUOTE_PREVIEW_CHARS).trimEnd()}…` : quote;
}

function tierLine(type: "free" | "discounted", thr: number, qualifies: boolean | null, t: Translate): string {
  const name = t(type === "free" ? "evidence.rule.tier_free" : "evidence.rule.tier_discount", { thr: `${thr}%` });
  const verdict = t(qualifies === true ? "evidence.rule.within" : qualifies === false ? "evidence.rule.above" : "evidence.rule.unknown");
  return `${name}: ${verdict}`;
}

const BADGE: Record<CheckedBy, { key: MessageKey; tone: string; Icon: typeof CircleCheck }> = {
  code: { key: "evidence.checked_by_code", tone: "ok", Icon: CircleCheck },
  you: { key: "evidence.you_confirmed", tone: "you", Icon: UserCheck },
  needs_checking: { key: "live.needs_checking", tone: "warn", Icon: TriangleAlert },
};

interface StepProps {
  title: string;
  summary: string;
  summaryLang?: string;
  checkedBy: CheckedBy;
  last?: boolean;
  children: ReactNode;
}

/**
 * One step: a heading holding a disclosure button named by the step's title. Who checked it and the one-line summary
 * follow the heading (and describe the button), so the heading's name stays short. The whole card is clickable.
 */
function Step({ title, summary, summaryLang, checkedBy, last = false, children }: StepProps) {
  const { t } = useI18n();
  const panelId = useId();
  const metaId = useId();
  const [open, setOpen] = useState(false);
  const badge = BADGE[checkedBy];
  return (
    <li className="evidence-step" data-last={last || undefined} data-checked-by={checkedBy}>
      <div className="evidence-card" data-open={open || undefined}>
        <h3 className="evidence-step-heading">
          <button type="button" className="evidence-toggle" aria-expanded={open} aria-controls={panelId}
            aria-describedby={metaId} onClick={() => setOpen((o) => !o)}>
            {title}
          </button>
        </h3>
        <p className="evidence-meta" id={metaId}>
          <span className="badge" data-tone={badge.tone}>
            <badge.Icon size={14} aria-hidden="true" />
            {t(badge.key)}
          </span>
          <span className="evidence-summary" lang={summaryLang}>{summary}</span>
        </p>
      </div>
      <div id={panelId} className="evidence-detail" hidden={!open}>
        {open && children}
      </div>
    </li>
  );
}

type PageLoad = { phase: "loading" } | { phase: "ready"; data: PolicyPage } | { phase: "failed" };

/** The quote boxed on the real policy page (the receipt endpoint), loaded when the policy step opens. */
function PolicyPageImage({ slug, page, quote, hospital, reduce }: {
  slug: string; page: number; quote: string; hospital: string; reduce: boolean;
}) {
  const t = useI18n().t;
  const [load, setLoad] = useState<PageLoad>({ phase: "loading" });
  const anchor = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let live = true;
    getPolicyPage(slug, page, quote).then(
      (data) => live && setLoad({ phase: "ready", data }),
      () => live && setLoad({ phase: "failed" }),
    );
    return () => {
      live = false;
    };
  }, [slug, page, quote]);
  if (load.phase === "failed") return null;
  return (
    <div ref={anchor} className="evidence-page">
      {load.phase === "ready" ? (
        <ReceiptPanel data={load.data} quote={quote} hospital={hospital} reduce={reduce}
          onClose={() => anchor.current?.closest("li")?.querySelector<HTMLButtonElement>(".evidence-toggle")?.focus()} />
      ) : (
        <p className="status-line" role="status">
          <span className="pulse-dot" aria-hidden="true" />
          <span>{t("wow.receipt.loading")}</span>
        </p>
      )}
    </div>
  );
}
