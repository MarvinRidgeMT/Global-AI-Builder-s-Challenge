"use client";

import { useCallback, useEffect, useId, useRef, useState, useSyncExternalStore, type KeyboardEvent } from "react";
import { AnimatePresence, motion } from "motion/react";
import { MapPanel } from "@/components/map/MapPanel";
import { UsMap } from "@/components/map/UsMap";
import {
  BANDS,
  POINTS,
  STATES,
  STATES_BY_SLUG,
  STATE_CODES,
  TOTALS,
  fmtCount,
  fmtDay,
  loadAtlas,
  stateName,
  type Atlas,
} from "@/components/map/mapModel";
import { WHOLE_MAP, type Limits, type MapView, type PolicyLimits } from "@/components/map/types";
import { StatusBanner } from "@/components/ui/StatusBanner";
import coverage from "@/lib/coverage.json";
import { useI18n } from "@/lib/i18n";
import { SOFT, useReducedMotionPref } from "@/lib/motion";

function safeUrl(url: unknown): string | null {
  if (typeof url !== "string") return null;
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : null;
  } catch {
    return null;
  }
}

const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** Each read policy's limits, from GET /api/hospitals. The map still draws from map_data.json when this fails. */
function useLimits(): Limits {
  const [limits, setLimits] = useState<Limits>({ status: "loading" });
  useEffect(() => {
    let live = true;
    fetch("/api/hospitals", { signal: AbortSignal.timeout(8000) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((body: { data?: unknown }) => {
        if (!live) return;
        if (!Array.isArray(body?.data)) throw new Error("no list");
        const rows: PolicyLimits[] = body.data
          .filter((h) => h && typeof h.slug === "string" && typeof h.name === "string")
          .map((h) => ({
            slug: h.slug,
            name: h.name,
            free: num(h.free_max_percent),
            discount: num(h.discount_max_percent),
            url: safeUrl(h.source_url),
          }));
        setLimits({ status: "ready", bySlug: new Map(rows.map((r) => [r.slug, r])) });
      })
      .catch(() => live && setLimits({ status: "failed" }));
    return () => {
      live = false;
    };
  }, []);
  return limits;
}

type AtlasLoad = { status: "idle" | "loading" | "failed" } | { status: "ready"; atlas: Atlas };

/** The shapes (about 80 KB) load when the section is about to scroll into view, not with the page. */
function useAtlas(target: React.RefObject<HTMLElement | null>): AtlasLoad {
  const [load, setLoad] = useState<AtlasLoad>({ status: "idle" });
  useEffect(() => {
    const el = target.current;
    if (!el) return;
    let live = true;
    const start = () => {
      setLoad({ status: "loading" });
      loadAtlas().then(
        (atlas) => live && setLoad({ status: "ready", atlas }),
        () => live && setLoad({ status: "failed" }),
      );
    };
    const io = new IntersectionObserver(
      (entries) => {
        if (!entries.some((e) => e.isIntersecting)) return;
        io.disconnect();
        start();
      },
      { rootMargin: "600px 0px" },
    );
    io.observe(el);
    return () => {
      live = false;
      io.disconnect();
    };
  }, [target]);
  return load;
}

const PHONE = "(max-width: 899px)";
function subscribePhone(onChange: () => void) {
  const mq = window.matchMedia(PHONE);
  mq.addEventListener("change", onChange);
  return () => mq.removeEventListener("change", onChange);
}
/** Below the tablet breakpoint the panel is a bottom sheet. False on the server. */
function useIsPhone(): boolean {
  return useSyncExternalStore(
    subscribePhone,
    () => window.matchMedia(PHONE).matches,
    () => false,
  );
}

interface CharityMapProps {
  /** Starts the bill flow at the top of the page. */
  onCheckBill?: () => void;
}

/** "Same bill, very different rules": a US map of the hospitals whose policies we've read. */
export function CharityMap({ onCheckBill }: CharityMapProps) {
  const { t, lang } = useI18n();
  const id = useId();
  const reduce = useReducedMotionPref();
  const phone = useIsPhone();
  const limits = useLimits();
  const sectionRef = useRef<HTMLElement>(null);
  const mapRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const selectRef = useRef<HTMLSelectElement>(null);
  const atlasLoad = useAtlas(sectionRef);
  const atlas = atlasLoad.status === "ready" ? atlasLoad.atlas : null;

  const [view, setView] = useState<MapView>(WHOLE_MAP);
  const [said, setSaid] = useState("");
  // Where focus goes once the view has rendered: the panel heading, or back to what opened it.
  const focusNext = useRef<string | null>(null);
  const openedFromList = useRef(false);
  // On a phone the sheet covers the lower part of the screen: bring the map up above it once the sheet is in.
  const liftMap = useRef(false);

  useEffect(() => {
    if (liftMap.current) {
      liftMap.current = false;
      if (window.matchMedia(PHONE).matches) {
        mapRef.current?.scrollIntoView({ block: "start", behavior: reduce ? "auto" : "smooth" });
      }
    }
    const target = focusNext.current;
    focusNext.current = null;
    if (!target) return;
    if (target === "heading") headingRef.current?.focus({ preventScroll: true });
    else if (target === "select") selectRef.current?.focus({ preventScroll: true });
    else sectionRef.current?.querySelector<HTMLElement>(target)?.focus({ preventScroll: true });
  }, [view, reduce]);

  const dotsIn = (code: string) => POINTS.filter((p) => p.state === code);

  const openState = useCallback(
    (code: string, fromList: boolean) => {
      if (!STATES[code]) return;
      openedFromList.current = fromList;
      focusNext.current = "heading";
      setView({ state: code, zoomed: false, slug: null });
      setSaid(t("map.announce_state", { state: stateName(code, t) }));
      liftMap.current = true;
    },
    [t],
  );

  const zoomIn = useCallback(
    (code: string, focusDot: boolean) => {
      const first = dotsIn(code)[0];
      if (focusDot) focusNext.current = first ? `[data-dot="${first.slug}"]` : "heading";
      setView({ state: code, zoomed: true, slug: null });
      setSaid(t("map.announce_zoom", { state: stateName(code, t), n: dotsIn(code).length }));
    },
    [t],
  );

  // A click on the selected state zooms in; any other state opens its panel.
  function onState(code: string) {
    if (view.state === code && !view.slug) {
      if (!view.zoomed) zoomIn(code, false);
      return;
    }
    openState(code, false);
  }

  function onDot(slug: string) {
    if (!view.state) return;
    focusNext.current = "heading";
    setView({ state: view.state, zoomed: true, slug });
    setSaid(t("map.announce_policy", { name: POINTS.find((p) => p.slug === slug)?.name ?? "" }));
  }

  // One level up each time: dot -> state -> whole map.
  const back = useCallback(() => {
    if (view.slug) {
      focusNext.current = `[data-dot="${view.slug}"]`;
      setView({ ...view, slug: null });
      setSaid(t("map.announce_state", { state: stateName(view.state ?? "", t) }));
    } else if (view.state) {
      focusNext.current = openedFromList.current || !atlas?.byCode.has(view.state) ? "select" : `[data-state="${view.state}"]`;
      setView(WHOLE_MAP);
      setSaid(t("map.announce_us"));
    }
  }, [atlas, t, view]);

  function onKeyDown(e: KeyboardEvent) {
    if (e.key !== "Escape" || !view.state) return;
    e.preventDefault();
    back();
  }

  function checkBill() {
    setView(WHOLE_MAP);
    setSaid("");
    window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    onCheckBill?.();
  }

  const open = view.state !== null;
  const pct = (v: number | null) => (v === null ? t("map.not_stated") : `${Math.round(v)}%`);
  const sortedCodes = [...STATE_CODES].sort((a, b) => stateName(a, t).localeCompare(stateName(b, t), lang));
  const spring = reduce ? { duration: 0 } : SOFT;

  return (
    <section className="how charity-map" aria-labelledby={`${id}-title`} ref={sectionRef} onKeyDown={onKeyDown}>
      <h2 id={`${id}-title`}>{t("map.title")}</h2>
      <p className="map-lead">
        {t("map.lead", { n: TOTALS.policies, min: Math.round(TOTALS.free_min), max: Math.round(TOTALS.free_max) })}
      </p>

      <dl className="map-stats">
        <div>
          <dt>{t("map.stat_policies")}</dt>
          <dd>{fmtCount(coverage.policies_read, lang)}</dd>
        </div>
        <div>
          <dt>{t("map.stat_covered")}</dt>
          <dd>{fmtCount(coverage.hospitals_covered_by_a_policy, lang)}</dd>
        </div>
        <div>
          <dt>{t("map.stat_searchable")}</dt>
          <dd>{fmtCount(coverage.hospitals_searchable, lang)}</dd>
        </div>
      </dl>
      <p className="map-source">
        {t("map.coverage_source", { date: fmtDay(coverage.cms_released, lang) })}
        {coverage.irs_filing_estimates > 0 && (
          <> {t("map.coverage_estimates", { estimates: fmtCount(coverage.irs_filing_estimates, lang) })}</>
        )}
      </p>

      <div className="map-pick">
        <label htmlFor={`${id}-pick`}>{t("map.pick_label")}</label>
        <select
          id={`${id}-pick`}
          ref={selectRef}
          value={view.state ?? ""}
          onChange={(e) => (e.target.value ? openState(e.target.value, true) : view.state && setView(WHOLE_MAP))}
        >
          <option value="">{t("map.pick_all")}</option>
          {sortedCodes.map((code) => (
            <option key={code} value={code}>
              {stateName(code, t)}
            </option>
          ))}
        </select>
      </div>

      <div className="map-stage" data-open={open ? "" : undefined}>
        <motion.div
          className="map-frame"
          ref={mapRef}
          initial={false}
          animate={{ width: open && !phone ? "60%" : "100%" }}
          transition={spring}
        >
          {atlas ? (
            <UsMap
              atlas={atlas}
              view={view}
              limits={limits}
              reduce={reduce}
              onState={onState}
              onDot={onDot}
            />
          ) : (
            <div className="us-map is-waiting">
              {atlasLoad.status === "failed" ? (
                <StatusBanner variant="error" title={t("map.load_failed_title")}>
                  {t("map.load_failed")}
                </StatusBanner>
              ) : (
                <StatusBanner variant="info" size="compact">
                  {t("map.loading")}
                </StatusBanner>
              )}
            </div>
          )}
        </motion.div>

        <AnimatePresence initial={false}>
          {open && (
            <motion.div
              key={phone ? "sheet" : "side"}
              className="map-panel"
              role="region"
              aria-labelledby={`${id}-panel`}
              initial={reduce ? false : phone ? { y: "100%" } : { opacity: 0, x: 48 }}
              animate={phone ? { y: 0 } : { opacity: 1, x: 0 }}
              exit={reduce ? { opacity: 0, transition: { duration: 0 } } : phone ? { y: "100%" } : { opacity: 0, x: 96 }}
              transition={spring}
            >
              <MapPanel
                view={view}
                limits={limits}
                reduce={reduce}
                titleId={`${id}-panel`}
                headingRef={headingRef}
                onBack={back}
                onZoom={() => view.state && zoomIn(view.state, true)}
                onCheckBill={checkBill}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <ul className="map-legend">
        {BANDS.map(({ band, key }) => (
          <li key={band}>
            <span className={`map-swatch fill-${band}`} aria-hidden="true" /> {t(key)}
          </li>
        ))}
        <li>
          <span className="map-swatch is-law" aria-hidden="true" /> {t("map.legend_law")}
        </li>
      </ul>

      <p className="sr-only" role="status" aria-live="polite">
        {said}
      </p>

      {/* sr-only on a wrapper: a <table> ignores the 1px width and pushed phone pages to ~1350px wide. */}
      <div className="sr-only">
        <table>
          <caption>{t("map.table_caption")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("map.col_hospital")}</th>
              <th scope="col">{t("map.col_state")}</th>
              <th scope="col">{t("map.col_free")}</th>
              <th scope="col">{t("map.col_discount")}</th>
            </tr>
          </thead>
          <tbody>
            {POINTS.map((p) => {
              const row = limits.status === "ready" ? limits.bySlug.get(p.slug) : undefined;
              return (
                <tr key={p.slug}>
                  <th scope="row">{p.name}</th>
                  <td>{(STATES_BY_SLUG.get(p.slug) ?? [p.state]).map((s) => stateName(s, t)).join(", ")}</td>
                  <td>{row ? pct(row.free) : t("map.limits_unknown")}</td>
                  <td>{row ? pct(row.discount) : t("map.limits_unknown")}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
