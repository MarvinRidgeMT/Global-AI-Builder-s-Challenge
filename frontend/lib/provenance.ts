// Where an AI-backed answer came from (rubric R1, honest demo). Read ONLY from the API envelope's
// `source` / `cached` fields (backend/app.py `_envelope`), never guessed from env vars.
// Plain functions with no imports, so `node --test lib/provenance.test.mjs` can run them directly.

export const CACHED_KINDS = ["sample_bill", "saved_policy"] as const;
export type CachedKind = (typeof CACHED_KINDS)[number];

export interface Provenance {
  source: "live" | "cache";
  cached: CachedKind[];
}

export type SavedMessageKey = `saved.${CachedKind}`;

export function provenanceOf(envelope: unknown): Provenance | null {
  if (!envelope || typeof envelope !== "object") return null;
  const { source, cached } = envelope as { source?: unknown; cached?: unknown };
  if ((source !== "live" && source !== "cache") || !Array.isArray(cached)) return null;
  const kinds = cached.filter((c): c is CachedKind => (CACHED_KINDS as readonly unknown[]).includes(c));
  return { source, cached: kinds };
}

/** One badge message per kind of saved result. Nothing for a live answer or an unknown one. */
export function savedMessages(provenance: Provenance | null | undefined): SavedMessageKey[] {
  if (!provenance || provenance.source !== "cache") return [];
  return provenance.cached.map((kind): SavedMessageKey => `saved.${kind}`);
}

/** A copy of an object payload with `provenance` added. Lists and missing provenance pass through unchanged. */
export function attachProvenance<T>(data: T, provenance: Provenance | null): T {
  if (!provenance || !data || typeof data !== "object" || Array.isArray(data)) return data;
  return { ...data, provenance };
}
