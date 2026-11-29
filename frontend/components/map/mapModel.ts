import mapData from "@/lib/map_data.json";
import type { Lang, MessageKey, Translate } from "@/lib/i18n";

/** Everything the map knows without the network: frontend/lib/map_data.json (scripts/map_data.py). */

export interface StateInfo {
  searchable: number;
  covered: number;
  policies: string[];
  best_free: number | null;
  law: boolean;
}

export interface PolicyPoint {
  slug: string;
  name: string;
  state: string;
  city: string;
  lon: number;
  lat: number;
  source: string;
  source_url: string | null;
  hospital?: string;
}

/** Only http(s) links are ever put in an href. */
export function safeUrl(url: unknown): string | null {
  if (typeof url !== "string") return null;
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : null;
  } catch {
    return null;
  }
}

export interface StateLaw {
  summary_en: string;
  summary_es: string;
  citation: string;
  url: string;
  checked_on: string;
}

export const TOTALS = mapData.meta.totals;
export const LAWS = mapData.laws as Record<string, StateLaw | undefined>;
export const STATES = mapData.states as Record<string, StateInfo>;
export const POINTS = mapData.points as PolicyPoint[];
export const POINT_BY_SLUG = new Map(POINTS.map((p) => [p.slug, p]));
export const STATE_CODES = Object.keys(STATES);

/** Every state a policy applies in (a system's dot sits only at its main hospital). */
export const STATES_BY_SLUG = new Map<string, string[]>();
for (const [code, info] of Object.entries(STATES)) {
  for (const slug of info.policies) STATES_BY_SLUG.set(slug, [...(STATES_BY_SLUG.get(slug) ?? []), code]);
}

// The atlas keys its shapes by Census FIPS code.
export const FIPS: Record<string, string> = {
  "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC",
  "12": "FL", "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
  "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT",
  "31": "NE", "32": "NV", "33": "NH", "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
  "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
  "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI", "56": "WY",
};

export type Band = "200" | "250" | "300" | "400" | "none";
export const BANDS: { band: Band; key: MessageKey }[] = [
  { band: "200", key: "map.band_200" },
  { band: "250", key: "map.band_250" },
  { band: "300", key: "map.band_300" },
  { band: "400", key: "map.band_400" },
  { band: "none", key: "map.band_none" },
];

export function bandOf(free: number | null): Band {
  if (free === null) return "none";
  if (free <= 200) return "200";
  if (free <= 250) return "250";
  if (free <= 300) return "300";
  return "400";
}

/** The fill class for a state: its band, or "empty" when no read policy applies there. */
export function stateBand(code: string): Band | "empty" {
  const info = STATES[code];
  return info && info.policies.length > 0 ? bandOf(info.best_free) : "empty";
}

export const stateName = (code: string, t: Translate) => t(`state.${code}` as MessageKey);

export const fmtCount = (n: number, lang: Lang) => n.toLocaleString(lang);

export function searchableText(n: number, lang: Lang, t: Translate): string {
  return n === 1 ? t("map.searchable_one") : t("map.searchable_n", { n: fmtCount(n, lang) });
}

/** "California: free care up to 400% of the poverty line, a state law, 378 hospitals you can search". */
export function stateLabel(code: string, lang: Lang, t: Translate): string {
  const info = STATES[code];
  const parts = [
    info.policies.length === 0
      ? t("map.aria_no_policy")
      : info.best_free === null
        ? t("map.aria_not_stated")
        : t("map.aria_free", { pct: Math.round(info.best_free) }),
    ...(info.law ? [t("map.aria_law")] : []),
    searchableText(info.searchable, lang, t),
  ];
  return `${stateName(code, t)}: ${parts.join(", ")}`;
}

/** An ISO day ("2026-11-22") in the reader's language, without crossing time zones. */
export function fmtDay(iso: string, lang: Lang): string {
  const date = new Date(`${iso}T12:00:00`);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(lang, { year: "numeric", month: "long", day: "numeric" });
}

export function listText(items: string[], lang: Lang): string {
  try {
    return new Intl.ListFormat(lang, { style: "long", type: "conjunction" }).format(items);
  } catch {
    return items.join(", ");
  }
}

// ---- the atlas (lazy) ----

export const MAP_W = 975;
export const MAP_H = 610;

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
export const FULL_BOX: Box = { x: 0, y: 0, w: MAP_W, h: MAP_H };

export interface StateShape {
  code: string;
  d: string;
  /** Where the hover label points. */
  cx: number;
  cy: number;
  /** The view when zoomed in to this state: its bounds plus padding, in the map's own proportions. */
  zoom: Box;
}

export interface Atlas {
  shapes: StateShape[];
  byCode: Map<string, StateShape>;
  /** Each policy's point in map units. */
  dots: Map<string, { x: number; y: number }>;
}

const ZOOM_PAD = 0.18;
const MIN_ZOOM_W = 150; // Rhode Island and DC would otherwise fill the frame with a few jagged lines

function zoomBox([[x0, y0], [x1, y1]]: [[number, number], [number, number]]): Box {
  let w = Math.max((x1 - x0) * (1 + 2 * ZOOM_PAD), MIN_ZOOM_W);
  let h = (y1 - y0) * (1 + 2 * ZOOM_PAD);
  if (w / h > MAP_W / MAP_H) h = (w * MAP_H) / MAP_W;
  else w = (h * MAP_W) / MAP_H;
  return { x: (x0 + x1) / 2 - w / 2, y: (y0 + y1) / 2 - h / 2, w, h };
}

/** Shapes from us-atlas (pre-projected Albers USA) and the policy points, projected the same way. */
export async function loadAtlas(): Promise<Atlas> {
  const [{ geoAlbersUsa, geoPath }, { feature }, topology] = await Promise.all([
    import("d3-geo"),
    import("topojson-client"),
    import("us-atlas/states-albers-10m.json").then((m) => m.default as unknown as TopoJSON.Topology),
  ]);
  const path = geoPath();
  const collection = feature(topology, topology.objects.states) as GeoJSON.FeatureCollection;
  const shapes: StateShape[] = [];
  for (const f of collection.features) {
    const code = FIPS[String(f.id)];
    const d = path(f);
    if (!code || !d || !STATES[code]) continue;
    const [cx, cy] = path.centroid(f);
    shapes.push({ code, d, cx, cy, zoom: zoomBox(path.bounds(f)) });
  }
  // The projection states-albers-10m.json was made with, so the dots line up with the shapes.
  const project = geoAlbersUsa().scale(1300).translate([487.5, 305]);
  const dots = new Map<string, { x: number; y: number }>();
  for (const p of POINTS) {
    const xy = project([p.lon, p.lat]);
    if (xy) dots.set(p.slug, { x: xy[0], y: xy[1] });
  }
  return { shapes, byCode: new Map(shapes.map((s) => [s.code, s])), dots };
}
