// Run: node --test frontend/lib/demoTriggers.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { simulationFrom, triggersEnabled, withSimulation } from "./demoTriggers.ts";

test("demo triggers are on only when the flag is exactly 1", () => {
  assert.equal(triggersEnabled("1"), true);
  for (const off of [undefined, "", "0", "true", "yes", " 1"]) assert.equal(triggersEnabled(off), false, String(off));
});

test("?simulate=ai_down is read only while triggers are on", () => {
  assert.equal(simulationFrom("?simulate=ai_down", true), "ai_down");
  assert.equal(simulationFrom("?lang=es&simulate=ai_down", true), "ai_down");
  assert.equal(simulationFrom("?simulate=ai_down", false), null, "production ignores it");
  assert.equal(simulationFrom("?simulate=everything_down", true), null, "unknown simulations are ignored");
  assert.equal(simulationFrom("", true), null);
});

test("the simulation is passed to the API as a query parameter", () => {
  assert.equal(withSimulation("/api/bill/read", "ai_down"), "/api/bill/read?simulate=ai_down");
  assert.equal(withSimulation("/api/policy/read", null), "/api/policy/read");
});
