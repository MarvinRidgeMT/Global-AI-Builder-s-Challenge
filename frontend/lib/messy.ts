// Three messy fictional documents for the video and /states: the app's real reads, saved by scripts/make_messy_demo.py
// from the last messy-document benchmark run (eval/results/bench_messy_bills.json). Nothing here is typed by hand.

import samples from "./messySamples.json";
import { parseTriage } from "./triage";
import type { BillReadData } from "./types";

export type MessySampleId = "collections" | "page2" | "accounts";

export interface MessySample {
  id: MessySampleId;
  /** Public path of the fictional image the picker uploads. */
  image: string;
  read: BillReadData;
}

function asRead(raw: Record<string, unknown>): BillReadData {
  const base = raw as unknown as BillReadData;
  return {
    ...base,
    fields_to_confirm: base.fields_to_confirm ?? [],
    weak_fields: base.weak_fields ?? [],
    unreadable: base.unreadable === true,
    quality: { ok: base.quality?.ok !== false, checked: base.quality?.checked === true, reasons: base.quality?.reasons ?? [] },
    triage: parseTriage(raw.triage),
    page_count: 1,
  };
}

export const MESSY_SAMPLES: MessySample[] = samples.samples.map((s) => ({
  id: s.id as MessySampleId,
  image: s.image,
  read: asRead(s.read as Record<string, unknown>),
}));
