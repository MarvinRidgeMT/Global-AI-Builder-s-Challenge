// A hospital from the national (CMS) list that has no policy read yet. The patient picked it in search, or the
// bill matched it; the "not listed" screen shows its phone number. Memory only, like everything else.

/** What the hospital reported to the IRS (Form 990 Schedule H; backend/irs_estimates.py). Public filing facts. */
export interface IrsEstimate {
  free: number | null;
  discounted: number | null;
  /** The filing describes the limit in words: show "see the filing", never a number. */
  otherText: string | null;
  /** "organization": the hospital's own line was blank, so this is the whole organization's answer. */
  valueLevel: string;
  taxYear: string;
  orgName: string;
  filingUrl: string | null;
  /** Has a free-care number the engine can use. */
  usable: boolean;
}

export interface CmsFacility {
  ccn: string;
  name: string;
  city: string;
  state: string;
  phone: string;
  /** Only for a hospital with no policy read yet. */
  estimate?: IrsEstimate | null;
}

export function asEstimate(raw: unknown): IrsEstimate | null {
  if (!raw || typeof raw !== "object") return null;
  const e = raw as Record<string, unknown>;
  const num = (k: string) => (typeof e[k] === "number" && Number.isFinite(e[k]) ? (e[k] as number) : null);
  const str = (k: string) => (typeof e[k] === "string" ? (e[k] as string) : "");
  const url = str("filing_url");
  return {
    free: num("free_care_fpl_percent"),
    discounted: num("discounted_care_fpl_percent"),
    otherText: str("other_text") || null,
    valueLevel: str("value_level"),
    taxYear: str("tax_year"),
    orgName: str("org_name"),
    filingUrl: /^https:\/\//.test(url) ? url : null,
    usable: e.usable === true && num("free_care_fpl_percent") !== null,
  };
}

let picked: CmsFacility | null = null;

export function setCmsPick(f: CmsFacility | null): void {
  picked = f;
}

/** The facility the patient picked from the search, whatever its name (the bill's hospital box may be empty). */
export function cmsPicked(): CmsFacility | null {
  return picked;
}

/** The facility the patient picked, if it is the hospital now on the "not listed" screen. */
export function cmsPickFor(name: string): CmsFacility | null {
  if (!picked) return null;
  const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  return norm(picked.name) === norm(name) ? picked : null;
}

export function asCmsFacility(raw: unknown): CmsFacility | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  const s = (k: string) => (typeof r[k] === "string" ? (r[k] as string) : "");
  return s("ccn") && s("name")
    ? { ccn: s("ccn"), name: s("name"), city: s("city"), state: s("state"), phone: s("phone"), estimate: asEstimate(r.estimate) }
    : null;
}

/** POST /api/hospitals/cms: the national-list facility for a hospital name (+ state), or null. Never throws.
 *  POST so the name from the patient's bill never goes in a URL. */
export async function lookupCms(name: string, state: string): Promise<CmsFacility | null> {
  if (!name.trim()) return null;
  const known = cmsPickFor(name);
  if (known) return known;
  try {
    const res = await fetch("/api/hospitals/cms", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ hospital_name: name.slice(0, 300), state: state.slice(0, 2) }),
      signal: AbortSignal.timeout(6000),
    });
    const body = (await res.json()) as { data?: unknown };
    return asCmsFacility(body?.data);
  } catch {
    return null;
  }
}
