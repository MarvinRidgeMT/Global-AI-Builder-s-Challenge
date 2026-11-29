"use client";

import { useState, type KeyboardEvent } from "react";
import { motion } from "motion/react";
import { useI18n } from "@/lib/i18n";
import { SOFT } from "@/lib/motion";
import {
  FULL_BOX,
  MAP_H,
  MAP_W,
  POINTS,
  STATES,
  bandOf,
  searchableText,
  stateBand,
  stateLabel,
  stateName,
  type Atlas,
  type Box,
} from "./mapModel";
import type { Limits, MapView } from "./types";

interface UsMapProps {
  atlas: Atlas;
  view: MapView;
  limits: Limits;
  reduce: boolean;
  onState: (code: string) => void;
  onDot: (slug: string) => void;
}

const boxText = (b: Box) => `${b.x} ${b.y} ${b.w} ${b.h}`;
/** A map position as a percent of the frame, for the HTML laid over the SVG. */
const place = (x: number, y: number, b: Box) => ({ left: `${((x - b.x) / b.w) * 100}%`, top: `${((y - b.y) / b.h) * 100}%` });

/** The states as inline SVG buttons, the policy dots (when zoomed in) and the hover label. */
export function UsMap({ atlas, view, limits, reduce, onState, onDot }: UsMapProps) {
  const { t, lang } = useI18n();
  const [hover, setHover] = useState<string | null>(null);
  const [focus, setFocus] = useState<string | null>(null);

  const selected = view.state ? atlas.byCode.get(view.state) : undefined;
  const box = view.zoomed && selected ? selected.zoom : FULL_BOX;
  const pointed = atlas.byCode.get(hover ?? focus ?? "");
  const dots = view.zoomed && view.state ? POINTS.filter((p) => p.state === view.state && atlas.dots.has(p.slug)) : [];

  function onKey(e: KeyboardEvent, code: string) {
    if (e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    onState(code);
  }

  return (
    <div className="us-map" data-selected={view.state ? "" : undefined} data-zoomed={view.zoomed ? "" : undefined}>
      <motion.svg
        viewBox={boxText(FULL_BOX)}
        width={MAP_W}
        height={MAP_H}
        role="group"
        aria-label={t("map.svg_label")}
        initial={false}
        animate={{ viewBox: boxText(box) }}
        transition={reduce ? { duration: 0 } : SOFT}
      >
        {atlas.shapes.map((s) => (
          <path
            key={s.code}
            d={s.d}
            className={`map-state fill-${stateBand(s.code)}${view.state === s.code ? " is-selected" : ""}`}
            data-state={s.code}
            role="button"
            tabIndex={0}
            aria-label={stateLabel(s.code, lang, t)}
            aria-pressed={view.state === s.code}
            onClick={() => onState(s.code)}
            onKeyDown={(e) => onKey(e, s.code)}
            onPointerEnter={(e) => e.pointerType === "mouse" && setHover(s.code)}
            onPointerLeave={() => setHover((h) => (h === s.code ? null : h))}
            onFocus={(e) => setFocus(e.currentTarget.matches(":focus-visible") ? s.code : null)}
            onBlur={() => setFocus((f) => (f === s.code ? null : f))}
          />
        ))}
        {/* Drawn over the fills, so an outline is never half hidden under a neighbor. */}
        <g aria-hidden="true" className="map-rings">
          {atlas.shapes
            .filter((s) => STATES[s.code].law)
            .map((s) => (
              <g key={s.code} className={view.state && view.state !== s.code ? "is-dim" : undefined}>
                <path d={s.d} className="ring-law-under" />
                <path d={s.d} className="ring-law" />
              </g>
            ))}
          {hover && hover !== view.state && atlas.byCode.has(hover) && (
            <path d={atlas.byCode.get(hover)!.d} className="ring-hover" />
          )}
          {selected && <path d={selected.d} className="ring-selected" />}
          {focus && atlas.byCode.has(focus) && (
            <>
              <path d={atlas.byCode.get(focus)!.d} className="ring-focus-under" />
              <path d={atlas.byCode.get(focus)!.d} className="ring-focus" />
            </>
          )}
        </g>
      </motion.svg>

      {pointed && !view.zoomed && (
        <p className="map-hover" style={place(pointed.cx, pointed.cy, box)} aria-hidden="true">
          <b>{stateName(pointed.code, t)}</b>
          <span>{searchableText(STATES[pointed.code].searchable, lang, t)}</span>
        </p>
      )}

      {dots.map((p, i) => {
        const xy = atlas.dots.get(p.slug)!;
        const row = limits.status === "ready" ? limits.bySlug.get(p.slug) : undefined;
        return (
          <motion.button
            key={p.slug}
            type="button"
            className={`map-dot ${row ? `fill-${bandOf(row.free)}` : "fill-unknown"}${view.slug === p.slug ? " is-open" : ""}`}
            data-dot={p.slug}
            style={place(xy.x, xy.y, box)}
            aria-pressed={view.slug === p.slug}
            aria-label={
              !row
                ? `${p.name}, ${stateName(p.state, t)}`
                : row.free === null
                  ? t("map.dot_label_unknown", { name: p.name, state: stateName(p.state, t) })
                  : t("map.dot_label", { name: p.name, state: stateName(p.state, t), free: `${Math.round(row.free)}%` })
            }
            onClick={() => onDot(p.slug)}
            initial={reduce ? false : { opacity: 0, scale: 0.6 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={reduce ? { duration: 0 } : { ...SOFT, delay: 0.15 + i * 0.05 }}
          >
            <span className="map-dot-city" aria-hidden="true">
              {p.city}
            </span>
          </motion.button>
        );
      })}
    </div>
  );
}
