/** What the map is showing: the whole country, one state (maybe zoomed in), or one policy's dot. */
export interface MapView {
  state: string | null;
  zoomed: boolean;
  slug: string | null;
}

export const WHOLE_MAP: MapView = { state: null, zoomed: false, slug: null };

/** One read policy's limits, from GET /api/hospitals. */
export interface PolicyLimits {
  slug: string;
  name: string;
  free: number | null;
  discount: number | null;
  url: string | null;
}

export type Limits =
  | { status: "loading" }
  | { status: "failed" }
  | { status: "ready"; bySlug: Map<string, PolicyLimits> };
