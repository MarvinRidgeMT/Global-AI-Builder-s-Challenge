"use client";

import { useEffect, useId, useState, type KeyboardEvent } from "react";
import { Search } from "lucide-react";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { searchHospitals, type HospitalHit } from "@/lib/api";
import { setCmsPick, type CmsFacility } from "@/lib/cmsPick";
import { NOT_LISTED, useHospitals } from "@/lib/hospitals";
import { useT } from "@/lib/i18n";
import { filterHospitals } from "@/lib/search";
import type { Hospital } from "@/lib/types";

/** The patient's choice: a hospital, "my hospital isn't listed", or nothing yet. */
export type HospitalPick = Hospital | typeof NOT_LISTED | null;

const DEBOUNCE_MS = 200;
const MIN_REMOTE_CHARS = 2;

interface HospitalSearchProps {
  value: HospitalPick;
  onChange: (pick: HospitalPick) => void;
  /** True when the current value is our guess from the bill, so we say so. */
  matched: boolean;
  /** True when we tried to match the bill's hospital and found nothing close enough. */
  matchFailed?: boolean;
  /** True when the patient tried to continue without choosing. */
  showRequired: boolean;
}

type Remote = { q: string; hits: HospitalHit[] } | null;

const label = (h: Hospital) => (h.state ? `${h.name} (${h.state})` : h.name);

/**
 * "Which hospital is this?" An ARIA 1.2 combobox: type to search (debounced, backend fuzzy search,
 * the loaded list as a fallback), arrows to move, Enter to pick, Escape to close.
 * "My hospital isn't listed" is always the last option.
 */
export function HospitalSearch({ value, onChange, matched, matchFailed = false, showRequired }: HospitalSearchProps) {
  const t = useT();
  const id = useId();
  const listId = `${id}-list`;
  const hintId = `${id}-hint`;
  const all = useHospitals();
  const [changing, setChanging] = useState(false);
  const [query, setQuery] = useState<string | null>(null); // null = show the chosen value
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [remote, setRemote] = useState<Remote>(null);
  // A hospital from the national list with no policy yet: the value is NOT_LISTED, but we keep its name on show.
  const [noPolicy, setNoPolicy] = useState<CmsFacility | null>(null);

  const chosen = value && value !== NOT_LISTED ? value : null;
  const notListedLabel = noPolicy ? `${noPolicy.name} (${noPolicy.state})` : t("hospital.not_listed");
  const shown = query ?? (chosen ? label(chosen) : value === NOT_LISTED ? notListedLabel : "");
  const q = (query ?? "").trim();
  const wantsRemote = q.length >= MIN_REMOTE_CHARS;

  // Ask the backend after a short pause. Until it answers (or if it can't), filter the list we already have.
  useEffect(() => {
    if (!wantsRemote) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      searchHospitals(q, controller.signal).then(
        (hits) => setRemote({ q, hits }),
        () => {
          if (!controller.signal.aborted) setRemote({ q, hits: filterHospitals(all, q).map((h) => ({ ...h, city: null })) });
        },
      );
    }, DEBOUNCE_MS);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [q, wantsRemote, all]);

  const settled = !wantsRemote || remote?.q === q;
  const results = wantsRemote && remote?.q === q ? remote.hits : filterHospitals(all, q);
  const options: HospitalPick[] = [...results, NOT_LISTED];
  const activeIndex = active >= options.length ? options.length - 1 : active;
  const optionId = (i: number) => `${id}-opt-${i}`;

  if (matched && chosen && !changing) {
    return (
      <div className="form-field">
        <p className="match-line" aria-live="polite">
          {t("hospital.we_think")} <strong>{chosen.name}</strong>
          {chosen.state ? ` (${chosen.state})` : ""}
          {" — "}
          <button type="button" className="text-link inline-btn" onClick={() => setChanging(true)}>
            {t("hospital.change")}
          </button>
        </p>
      </div>
    );
  }

  function pick(next: HospitalPick) {
    const hit = next && next !== NOT_LISTED ? (next as HospitalHit) : null;
    // No policy read (with or without an IRS-filing estimate): the "not listed" path, which offers the estimate.
    const cmsOnly = (hit?.status === "none" || hit?.status === "estimate") && hit.cms ? hit.cms : null;
    setNoPolicy(cmsOnly);
    setCmsPick(cmsOnly);
    // No policy yet: this is the "not listed" path (how to get the policy, the hospital's phone, live mode).
    onChange(cmsOnly ? NOT_LISTED : next);
    setQuery(null);
    setOpen(false);
    setActive(-1);
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    switch (e.key) {
      case "ArrowDown":
        e.preventDefault();
        if (!open) {
          setOpen(true);
          setActive(0);
        } else {
          setActive((i) => Math.min(i + 1, options.length - 1));
        }
        break;
      case "ArrowUp":
        e.preventDefault();
        if (!open) {
          setOpen(true);
          setActive(options.length - 1);
        } else {
          setActive((i) => Math.max(i - 1, 0));
        }
        break;
      case "Enter":
        if (open && activeIndex >= 0) {
          e.preventDefault();
          pick(options[activeIndex]);
        }
        break;
      case "Escape":
        if (open) {
          e.preventDefault();
          setOpen(false);
          setActive(-1);
        } else if (shown) {
          e.preventDefault();
          setQuery("");
          if (value !== null) onChange(null);
        }
        break;
    }
  }

  const invalid = showRequired && value === null;
  const count = results.length;
  const announce = !open
    ? ""
    : !settled
      ? t("hospital.searching")
      : count === 0
        ? t("hospital.no_results")
        : count === 1
          ? t("hospital.results_one")
          : t("hospital.results_many", { n: count });

  return (
    <div className="form-field">
      <label htmlFor={`${id}-input`}>{t("hospital.label")}</label>
      <div className="combo-input">
        <Search size={18} aria-hidden="true" />
        <input
          id={`${id}-input`}
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={listId}
          aria-activedescendant={open && activeIndex >= 0 ? optionId(activeIndex) : undefined}
          aria-describedby={hintId}
          aria-invalid={invalid || undefined}
          autoComplete="off"
          spellCheck={false}
          placeholder={t("hospital.search_placeholder")}
          value={shown}
          autoFocus={changing}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
            setActive(-1);
            if (value !== null) onChange(null);
          }}
          onFocus={() => setOpen(true)}
          onClick={() => setOpen(true)}
          onBlur={() => {
            setOpen(false);
            setActive(-1);
          }}
          onKeyDown={onKeyDown}
        />
      </div>

      {open && (
        <ul className="combo-list" id={listId} role="listbox" aria-label={t("hospital.label")}>
          {options.map((opt, i) => {
            const isNotListed = opt === NOT_LISTED;
            const h = isNotListed ? null : (opt as HospitalHit);
            const selected = isNotListed ? value === NOT_LISTED : chosen?.slug === h?.slug;
            return (
              <li
                key={h ? h.slug : NOT_LISTED}
                id={optionId(i)}
                role="option"
                aria-selected={i === activeIndex}
                data-chosen={selected || undefined}
                className={isNotListed ? "not-listed" : undefined}
                // Keep focus in the input, so the list doesn't close before the click lands.
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => pick(opt)}
              >
                {h ? (
                  <>
                    <span>
                      {h.name}
                      {h.cms && (
                        <span className={h.status === "policy" ? "hit-status" : `hit-status ${h.status}`}>
                          {t(h.status === "none" ? "hospital.status_none"
                            : h.status === "estimate" ? "hospital.status_estimate" : "hospital.status_policy")}
                        </span>
                      )}
                    </span>
                    <small>{[h.city, h.state].filter(Boolean).join(", ")}</small>
                  </>
                ) : (
                  <span>{t("hospital.not_listed")}</span>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <p className="sr-only" aria-live="polite">
        {announce}
      </p>

      <div id={hintId}>
        {invalid ? (
          <StatusBanner variant="error" size="compact">
            {t("hospital.required")}
          </StatusBanner>
        ) : value === NOT_LISTED ? (
          <StatusBanner variant="info" size="compact">
            {noPolicy ? t("hospital.no_policy_hint", { hospital: noPolicy.name }) : t("hospital.not_listed_hint")}
          </StatusBanner>
        ) : value === null && matchFailed ? (
          <p className="hint">{t("hospital.no_match")}</p>
        ) : value === null ? (
          <p className="hint">{t("hospital.pick_hint")}</p>
        ) : null}
      </div>
    </div>
  );
}
