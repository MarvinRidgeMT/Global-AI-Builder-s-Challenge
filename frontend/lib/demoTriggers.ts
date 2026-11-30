// Demo/dev-only failure triggers (rubric R3). OFF unless NEXT_PUBLIC_DEMO_TRIGGERS=1 at build/dev time, so a
// production build never shows the demo buttons and never forwards ?simulate=. The backend has its own switch
// (DEMO_TRIGGERS=1, backend/demo_triggers.py) and ignores the parameter without it.
// Plain functions with no imports, so `node --test lib/demoTriggers.test.mjs` can run them directly.

export const SIMULATIONS = ["ai_down"] as const;
export type Simulation = (typeof SIMULATIONS)[number];

export function triggersEnabled(flag: string | undefined): boolean {
  return flag === "1";
}

export const DEMO_TRIGGERS = triggersEnabled(process.env.NEXT_PUBLIC_DEMO_TRIGGERS);

/** The simulation asked for in the page address (`?simulate=ai_down`), or null. Always null when triggers are off. */
export function simulationFrom(search: string, enabled: boolean): Simulation | null {
  if (!enabled) return null;
  const value = new URLSearchParams(search).get("simulate");
  return (SIMULATIONS as readonly string[]).includes(value ?? "") ? (value as Simulation) : null;
}

/** The simulation for this page view (browser only). */
export function currentSimulation(): Simulation | null {
  if (typeof window === "undefined") return null;
  return simulationFrom(window.location.search, DEMO_TRIGGERS);
}

export function withSimulation(path: string, simulation: Simulation | null): string {
  return simulation ? `${path}${path.includes("?") ? "&" : "?"}simulate=${simulation}` : path;
}

/** Real fixtures sent through the real endpoints. The blurry one is eval/data/bills/bill_12_very_blurry.jpg. */
export const BLURRY_SAMPLE = { url: "/samples/blurry-bill.jpg", name: "blurry-bill.jpg" } as const;
