// Run: node --test frontend/lib/shrink.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { FileTooLargeError, MAX_UPLOAD_BYTES, fitForUpload, isShrinkableImage, perFileBudget, scaledSize } from "./shrink.ts";

test("the budget stays under Vercel's 4.5 MB request limit", () => {
  assert.ok(MAX_UPLOAD_BYTES < 4.5 * 1024 * 1024);
  assert.ok(perFileBudget(1) < MAX_UPLOAD_BYTES);
  assert.ok(perFileBudget(4) * 4 < MAX_UPLOAD_BYTES);
  assert.equal(perFileBudget(0), perFileBudget(1));
});

test("scaledSize keeps the shape and never upscales", () => {
  assert.deepEqual(scaledSize(4032, 3024, 2400), { width: 2400, height: 1800 });
  assert.deepEqual(scaledSize(3024, 4032, 2400), { width: 1800, height: 2400 });
  assert.deepEqual(scaledSize(1200, 900, 2400), { width: 1200, height: 900 });
});

test("photos can be shrunk; PDFs can't", () => {
  assert.equal(isShrinkableImage("image/jpeg", "bill.jpg"), true);
  assert.equal(isShrinkableImage("", "IMG_0001.HEIC"), true);
  assert.equal(isShrinkableImage("image/png", "x"), true);
  assert.equal(isShrinkableImage("application/pdf", "bill.pdf"), false);
});

test("a file that already fits is sent unchanged (same bytes, so saved sample readings still match)", async () => {
  const small = { size: 1000, type: "image/jpeg", name: "sample-bill.jpg" };
  assert.equal(await fitForUpload(small), small);
});

test("a PDF that's too big gets the too-big error instead of a network error", async () => {
  const big = { size: MAX_UPLOAD_BYTES + 1, type: "application/pdf", name: "bill.pdf" };
  await assert.rejects(fitForUpload(big), FileTooLargeError);
});
