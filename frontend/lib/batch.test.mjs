// Run: node --test frontend/lib/batch.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import {
  CONCURRENCY,
  MAX_BATCH,
  MAX_RETRY_WAIT_S,
  RATE_LIMIT_WAITS_S,
  countRows,
  fieldsToConfirm,
  newRow,
  readWithBackoff,
  runLimited,
  takeBatch,
  updateRow,
} from "./batch.ts";

const FIELDS = ["hospital_name", "hospital_address", "amount_due", "service_date", "account_number"];
const file = (name) => ({ name });
const coded = (code, retryAfter = null) => Object.assign(new Error(code), { code, retryAfter });

test("never runs more than the limit at once, and runs every item once", async () => {
  let inFlight = 0;
  let peak = 0;
  const seen = [];
  await runLimited([1, 2, 3, 4, 5, 6, 7, 8], CONCURRENCY, async (n) => {
    inFlight += 1;
    peak = Math.max(peak, inFlight);
    await new Promise((r) => setTimeout(r, 5));
    seen.push(n);
    inFlight -= 1;
  });
  assert.equal(peak, CONCURRENCY);
  assert.deepEqual([...seen].sort((a, b) => a - b), [1, 2, 3, 4, 5, 6, 7, 8]);
});

test("one worker throwing does not stop the batch", async () => {
  const done = [];
  await runLimited([1, 2, 3], 2, async (n) => {
    if (n === 1) throw new Error("boom");
    done.push(n);
  });
  assert.deepEqual(done.sort(), [2, 3]);
});

test("stops starting new items once shouldStop says so", async () => {
  const started = [];
  let stop = false;
  await runLimited([1, 2, 3, 4, 5], 1, async (n) => {
    started.push(n);
    if (n === 2) stop = true;
  }, () => stop);
  assert.deepEqual(started, [1, 2]);
});

test("takes at most MAX_BATCH files and says how many were left out", () => {
  const files = Array.from({ length: MAX_BATCH + 3 }, (_, i) => i);
  assert.deepEqual(takeBatch(files), { taken: files.slice(0, MAX_BATCH), leftOut: 3 });
  assert.deepEqual(takeBatch([1, 2]), { taken: [1, 2], leftOut: 0 });
});

test("fields to confirm: flagged, blank, or under 0.8", () => {
  const read = {
    fields_to_confirm: ["account_number"],
    fields: {
      hospital_name: { value: "USA Health", confidence: 0.95 },
      hospital_address: { value: null, confidence: 0.9 },
      amount_due: { value: "$1.00", confidence: 0.79 },
      service_date: { value: "2026-08-14", confidence: 0.8 },
      account_number: { value: "UH-1", confidence: 0.99 },
    },
  };
  assert.deepEqual(fieldsToConfirm(read, FIELDS), ["hospital_address", "amount_due", "account_number"]);
});

test("updateRow returns a new array and leaves the old rows alone", () => {
  const rows = [newRow(file("a.jpg"), 0, "case-1"), newRow(file("b.jpg"), 1, "case-2")];
  const next = updateRow(rows, "bill-2", { status: "ready" });
  assert.equal(rows[1].status, "waiting");
  assert.equal(next[1].status, "ready");
  assert.equal(next[0], rows[0]);
});

test("counts ready and failed rows", () => {
  const rows = ["ready", "failed", "paused", "reading"].map((status, i) => ({ ...newRow(file(`${i}`), i, `c${i}`), status }));
  assert.deepEqual(countRows(rows), { total: 4, done: 3, ready: 1, failed: 2 });
});

test("rate_limited waits and tries again, then succeeds", async () => {
  let calls = 0;
  const waits = [];
  const slept = [];
  const out = await readWithBackoff(async () => {
    calls += 1;
    if (calls < 3) throw coded("rate_limited");
    return "read";
  }, (s) => waits.push(s), async (ms) => { slept.push(ms); });
  assert.deepEqual(out, { kind: "ok", value: "read" });
  assert.deepEqual(waits, [...RATE_LIMIT_WAITS_S]);
  assert.deepEqual(slept, RATE_LIMIT_WAITS_S.map((s) => s * 1000));
});

test("rate_limited too many times fails with its code", async () => {
  const out = await readWithBackoff(async () => { throw coded("rate_limited"); }, () => {}, async () => {});
  assert.deepEqual(out, { kind: "failed", code: "rate_limited", retryAfter: null });
});

test("waits exactly as long as the server's Retry-After says", async () => {
  let calls = 0;
  const waits = [];
  const out = await readWithBackoff(async () => {
    calls += 1;
    if (calls === 1) throw coded("rate_limited", 61);
    return "read";
  }, (s) => waits.push(s), async () => {});
  assert.deepEqual(out, { kind: "ok", value: "read" });
  assert.deepEqual(waits, [61]);
});

test("a Retry-After longer than MAX_RETRY_WAIT_S fails the row at once, keeping the wait", async () => {
  const waits = [];
  const out = await readWithBackoff(async () => { throw coded("rate_limited", MAX_RETRY_WAIT_S + 1); }, (s) => waits.push(s), async () => {});
  assert.deepEqual(out, { kind: "failed", code: "rate_limited", retryAfter: MAX_RETRY_WAIT_S + 1 });
  assert.deepEqual(waits, []);
});

test("ai_paused stops at once, with no waiting", async () => {
  const waits = [];
  const out = await readWithBackoff(async () => { throw coded("ai_paused"); }, (s) => waits.push(s), async () => {});
  assert.deepEqual(out, { kind: "paused" });
  assert.deepEqual(waits, []);
});

test("any other error fails right away with its code (or null)", async () => {
  assert.deepEqual(await readWithBackoff(async () => { throw coded("demo_only"); }, () => {}), { kind: "failed", code: "demo_only", retryAfter: null });
  assert.deepEqual(await readWithBackoff(async () => { throw new Error("x"); }, () => {}), { kind: "failed", code: null, retryAfter: null });
});
