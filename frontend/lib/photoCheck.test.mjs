// Run: node --test frontend/lib/photoCheck.test.mjs
// The browser port of the server's photo check, step by step against Pillow's own numbers
// (backend/tests/fixtures/quality/vectors.json, made by make_vectors.py), plus the shared thresholds.
import assert from "node:assert/strict";
import test from "node:test";
import {
  DARK_MEAN_MAX,
  MEASURE_WIDTH,
  MIN_SHORT_SIDE_PX,
  NOT_CHECKED,
  SHARPNESS_MIN,
  autocontrast,
  checkPhoto,
  laplacianVariance,
  toGray,
  verdict,
} from "./photoCheck.ts";
import cases from "../../backend/tests/fixtures/quality/cases.json" with { type: "json" };
import pillow from "../../backend/tests/fixtures/quality/vectors.json" with { type: "json" };

test("thresholds are the server's (shared cases.json)", () => {
  assert.deepEqual(
    { sharpness_min: SHARPNESS_MIN, min_short_side_px: MIN_SHORT_SIDE_PX, dark_mean_max: DARK_MEAN_MAX, measure_width: MEASURE_WIDTH },
    cases.thresholds,
  );
});

for (const v of pillow.vectors) {
  test(`autocontrast matches Pillow exactly: ${v.name}`, () => {
    assert.deepEqual(Array.from(autocontrast(Uint8Array.from(v.gray))), v.autocontrast);
  });

  test(`Laplacian variance matches Pillow within 0.5%: ${v.name}`, () => {
    const got = laplacianVariance(Uint8Array.from(v.autocontrast), v.width, v.height);
    const tolerance = Math.max(0.01, Math.abs(v.sharpness) * 0.005);
    assert.ok(Math.abs(got - v.sharpness) <= tolerance, `${v.name}: browser ${got}, Pillow ${v.sharpness}`);
  });
}

test("gray uses Pillow's rounded integer weights", () => {
  assert.deepEqual(Array.from(toGray(Uint8Array.from([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 10, 20, 30, 255]))), [76, 150, 29, 18]);
});

test("verdict applies the server's three rules in its order", () => {
  assert.deepEqual(verdict(149.9, 200, 1600, 2000).reasons, ["blurry"]);
  assert.deepEqual(verdict(150, 200, 1600, 2000).reasons, []);
  assert.deepEqual(verdict(600, 39.9, 1600, 499).reasons, ["too_small", "dark"]);
  assert.equal(verdict(600, 40, 500, 2000).ok, true);
});

test("anything the browser can't decode is NOT_CHECKED, never an error", async () => {
  assert.deepEqual(await checkPhoto(new Blob(["%PDF-1.7"], { type: "application/pdf" })), NOT_CHECKED);
  assert.deepEqual(await checkPhoto(new Blob(["not a jpeg"], { type: "image/jpeg" })), NOT_CHECKED);
});
