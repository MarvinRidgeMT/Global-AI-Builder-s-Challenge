"use client";

import { useEffect, useState, type RefObject } from "react";
import { ArrowLeft, MapPin, Scale } from "lucide-react";
import { PolicyReceipt } from "@/components/flow/PolicyReceipt";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { getFacts, type PolicyFacts } from "@/lib/extras";
import { useI18n, type MessageKey } from "@/lib/i18n";
import {
  LAWS,
  POINTS,
  POINT_BY_SLUG,
  STATES,
  STATES_BY_SLUG,
  fmtCount,
  fmtDay,
  listText,
  safeUrl,
  searchableText,
  stateName,
} from "./mapModel";
import type { Limits, MapView } from "./types";

interface MapPanelProps {
  view: MapView;
  limits: Limits;
  reduce: boolean;
  /** The shapes have loaded, so zooming in has something to show. */
  mapReady: boolean;
  titleId: string;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onBack: () => void;
  onZoom: () => void;
  onCheckBill: () => void;
}

/** The side panel (a bottom sheet on phones): one state, or one policy's dot. */
export function MapPanel({ view, limits, reduce, mapReady, titleId, headingRef, onBack, onZoom, onCheckBill }: MapPanelProps) {
  const { t } = useI18n();
  if (!view.state) return null;
  const name = stateName(view.state, t);
  return (
    <>
      <button type="button" className="map-back" onClick={onBack}>
        <ArrowLeft aria-hidden="true" size={18} />
        {view.slug ? t("map.back_state", { state: name }) : t("map.back_us")}
      </button>
      {view.slug ? (
        <PolicyBody slug={view.slug} limits={limits} reduce={reduce} titleId={titleId} headingRef={headingRef} />
      ) : (
        <StateBody
          code={view.state}
          zoomed={view.zoomed}
          mapReady={mapReady}
          limits={limits}
          titleId={titleId}
          headingRef={headingRef}
          onZoom={onZoom}
        />
      )}
      <div className="map-panel-actions">
        <Button variant="coral" onClick={onCheckBill}>
          {t("map.check_bill")}
        </Button>
      </div>
    </>
  );
}

function LimitsNotice({ limits }: { limits: Limits }) {
  const { t } = useI18n();
  if (limits.status === "loading") {
    return (
      <StatusBanner variant="info" size="compact">
        {t("map.limits_loading")}
      </StatusBanner>
    );
  }
  if (limits.status === "failed") {
    return (
      <StatusBanner variant="warning" title={t("map.limits_failed_title")}>
        {t("map.limits_failed")}
      </StatusBanner>
    );
  }
  return null;
}

/** The policy's limits (when they loaded) and the link to the policy itself (always). */
function PolicyLimitsLines({ slug, limits }: { slug: string; limits: Limits }) {
  const { t } = useI18n();
  const row = limits.status === "ready" ? limits.bySlug.get(slug) : undefined;
  const url = row?.url ?? safeUrl(POINT_BY_SLUG.get(slug)?.source_url);
  return (
    <>
      {row && (
        <>
          <p className="map-limit">
            {row.free === null ? t("map.free_none") : t("map.tip_free", { pct: `${Math.round(row.free)}%` })}
          </p>
          <p className="map-limit">
            {row.discount === null ? t("map.discount_none") : t("map.tip_discount", { pct: `${Math.round(row.discount)}%` })}
          </p>
        </>
      )}
      {url && (
        <a className="text-link policy-link" href={url} target="_blank" rel="noopener noreferrer">
          {t("result.read_policy")}
          <span className="sr-only"> {t("result.new_tab")}</span>
        </a>
      )}
    </>
  );
}

interface StateBodyProps {
  code: string;
  zoomed: boolean;
  mapReady: boolean;
  limits: Limits;
  titleId: string;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onZoom: () => void;
}

function StateBody({ code, zoomed, mapReady, limits, titleId, headingRef, onZoom }: StateBodyProps) {
  const { t, lang } = useI18n();
  const info = STATES[code];
  const law = LAWS[code];
  const hasDots = POINTS.some((p) => p.state === code);
  return (
    <>
      <h3 id={titleId} ref={headingRef} tabIndex={-1} className="map-panel-title">
        {stateName(code, t)}
      </h3>
      <ul className="map-panel-counts">
        <li>{searchableText(info.searchable, lang, t)}</li>
        <li>{t("map.covered_n", { n: fmtCount(info.covered, lang) })}</li>
      </ul>

      {info.policies.length === 0 ? (
        <p className="map-none">
          {info.searchable === 1 ? t("map.none_read_one") : t("map.none_read", { n: fmtCount(info.searchable, lang) })}
        </p>
      ) : (
        <>
          <h4 className="map-panel-sub">{t("map.panel_policies")}</h4>
          <LimitsNotice limits={limits} />
          <ul className="map-policies">
            {info.policies.map((slug) => (
              <li key={slug}>
                <b>{POINT_BY_SLUG.get(slug)?.name ?? slug}</b>
                <PolicyLimitsLines slug={slug} limits={limits} />
              </li>
            ))}
          </ul>
        </>
      )}

      {law && (
        <section className="extra-box law-box" aria-label={t("wow.law.title")}>
          <p className="extra-title">
            <Scale aria-hidden="true" size={18} /> {t("wow.law.title")}
          </p>
          <p lang={lang === "en" || lang === "es" ? undefined : "en"}>
            {lang === "es" ? law.summary_es : law.summary_en}.
          </p>
          <p>
            <a className="text-link" href={law.url} target="_blank" rel="noopener noreferrer">
              {t("wow.law.read", { citation: law.citation })}
              <span className="sr-only"> {t("result.new_tab")}</span>
            </a>
          </p>
          <p className="disclaimer mb-0">
            {t("map.law_checked", { date: fmtDay(law.checked_on, lang) })} {t("map.law_note")}
          </p>
        </section>
      )}

      {hasDots && mapReady && !zoomed && (
        <div className="map-panel-actions">
          <Button variant="ghost" onClick={onZoom}>
            <MapPin aria-hidden="true" />
            {t("map.see_dots")}
          </Button>
        </div>
      )}
    </>
  );
}

type FactsLoad = { slug: string; facts: PolicyFacts | null };

function useFacts(slug: string): "loading" | "failed" | PolicyFacts {
  const [load, setLoad] = useState<FactsLoad | null>(null);
  useEffect(() => {
    let live = true;
    getFacts(slug).then(
      (facts) => live && setLoad({ slug, facts }),
      () => live && setLoad({ slug, facts: null }),
    );
    return () => {
      live = false;
    };
  }, [slug]);
  if (load?.slug !== slug) return "loading";
  return load.facts ?? "failed";
}

interface PolicyBodyProps {
  slug: string;
  limits: Limits;
  reduce: boolean;
  titleId: string;
  headingRef: RefObject<HTMLHeadingElement | null>;
}

function PolicyBody({ slug, limits, reduce, titleId, headingRef }: PolicyBodyProps) {
  const { t, lang } = useI18n();
  const point = POINT_BY_SLUG.get(slug);
  const facts = useFacts(slug);
  if (!point) return null;
  const states = STATES_BY_SLUG.get(slug) ?? [point.state];
  const w = typeof facts === "object" ? facts.application_window : null;
  return (
    <>
      <h3 id={titleId} ref={headingRef} tabIndex={-1} className="map-panel-title is-policy">
        {point.name}
      </h3>
      <p className="map-where">
        <MapPin aria-hidden="true" size={16} /> {point.city}, {stateName(point.state, t)}
      </p>
      {point.source === "cms_zip" && point.hospital && (
        <p className="map-fine">{t("map.dot_at", { hospital: point.hospital })}</p>
      )}
      {point.source === "policy_zip" && <p className="map-fine">{t("map.dot_at_address")}</p>}
      {states.length > 1 && (
        <p className="map-fine">{t("map.applies_in", { states: listText(states.map((s) => stateName(s, t)), lang) })}</p>
      )}

      <LimitsNotice limits={limits} />
      <div className="map-policy-limits">
        <PolicyLimitsLines slug={slug} limits={limits} />
      </div>

      <h4 className="map-panel-sub">{t("map.window_title")}</h4>
      {facts === "loading" && (
        <StatusBanner variant="info" size="compact">
          {t("map.facts_loading")}
        </StatusBanner>
      )}
      {facts === "failed" && (
        <StatusBanner variant="warning" size="compact">
          {t("map.facts_failed")}
        </StatusBanner>
      )}
      {w &&
        (w.days === null ? (
          <p className="map-window">{t("map.window_none")}</p>
        ) : (
          <>
            <p className="map-window">
              {t(`map.window.${w.counted_from ?? "days_only"}` as MessageKey, { days: w.days })}
            </p>
            {w.quote && (
              <figure className="map-quote">
                <figcaption className="quote-lang">
                  {t("result.policy_text_label")}
                  {w.page !== null && <> · {t("map.window_page", { page: w.page })}</>}
                </figcaption>
                <blockquote lang="en">“{w.quote}”</blockquote>
              </figure>
            )}
            {typeof facts === "object" && facts.has_page_images && w.quote && w.page !== null && (
              <PolicyReceipt slug={slug} page={w.page} quote={w.quote} hospital={point.name} reduce={reduce} />
            )}
          </>
        ))}
    </>
  );
}
