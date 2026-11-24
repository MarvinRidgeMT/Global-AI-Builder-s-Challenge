// "Hand-checked by the team" chip for a policy read live (rubric R2). Data: /hand_check.json, built by
// scripts/hand_check_json.py from eval/results/live_mode_check.csv. A row counts only once a person filled in
// checked_by and reader_right, so before anyone checks the chip says "not yet checked", never a number.
// Plain functions with no imports, so `node --test lib/handCheck.test.mjs` can run them directly.

export interface HandCheckEntry {
  hospital: string;
  fields: number;
  checked: number;
  reader_right: number;
}

export type HandCheckKey = "live.hand_check_none" | "live.hand_check_all" | "live.hand_check_some";

function urlKey(url: string): string | null {
  try {
    const u = new URL(url.trim());
    return `${u.host.toLowerCase()}${u.pathname.replace(/\/+$/, "")}${u.search}`;
  } catch {
    return null;
  }
}

/** Same page, ignoring http vs https, host case and a trailing slash. */
export function sameUrl(a: string, b: string): boolean {
  const ka = urlKey(a);
  return ka !== null && ka === urlKey(b);
}

export function findHandCheck(data: unknown, url: string | null): HandCheckEntry | null {
  if (!url || !data || typeof data !== "object") return null;
  const policies = (data as { policies?: unknown }).policies;
  if (!policies || typeof policies !== "object") return null;
  for (const [key, entry] of Object.entries(policies as Record<string, unknown>)) {
    if (sameUrl(key, url) && entry && typeof entry === "object") return entry as HandCheckEntry;
  }
  return null;
}

const count = (n: unknown): number | null => (typeof n === "number" && Number.isInteger(n) && n >= 0 ? n : null);

export function handCheckMessage(entry: HandCheckEntry): { key: HandCheckKey; vars: Record<string, number> } {
  const total = count(entry.fields);
  const checked = count(entry.checked);
  const right = count(entry.reader_right);
  if (total === null || checked === null || right === null || checked === 0 || right > checked || checked > total) {
    return { key: "live.hand_check_none", vars: {} };
  }
  if (checked === total) return { key: "live.hand_check_all", vars: { right, total } };
  return { key: "live.hand_check_some", vars: { right, checked, total } };
}
