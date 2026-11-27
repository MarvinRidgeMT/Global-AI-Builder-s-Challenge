// A hospital from the national (CMS) list that has no policy read yet. The patient picked it in search, or the
// bill matched it; the "not listed" screen shows its phone number. Memory only, like everything else.

export interface CmsFacility {
  ccn: string;
  name: string;
  city: string;
  state: string;
  phone: string;
}

let picked: CmsFacility | null = null;

export function setCmsPick(f: CmsFacility | null): void {
  picked = f;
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
  return s("ccn") && s("name") ? { ccn: s("ccn"), name: s("name"), city: s("city"), state: s("state"), phone: s("phone") } : null;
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
