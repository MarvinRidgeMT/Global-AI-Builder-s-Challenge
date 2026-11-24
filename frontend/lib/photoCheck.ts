// In-browser photo check before upload: the same plain-code test as the server (backend/bill_reader/quality.py),
// so a poor photo gets "Retake?" instantly and nothing is sent unless the person chooses to.
// Sharpness = variance of the Laplacian on a grayscale copy scaled to 1000 px wide and auto-contrasted (1% cutoff);
// same thresholds as the server. Both are tested on the same fixtures (backend/tests/fixtures/quality/cases.json).
// The pure functions below take pixel arrays, so `node --test lib/photoCheck.test.mjs` runs them without a browser.

export const SHARPNESS_MIN = 150;
export const MIN_SHORT_SIDE_PX = 500;
export const DARK_MEAN_MAX = 40;
export const MEASURE_WIDTH = 1000;
const AUTOCONTRAST_CUTOFF_PCT = 1;

export type PhotoReason = "blurry" | "too_small" | "dark";

export interface PhotoCheck {
  /** False when the browser can't decode the file (PDF, HEIC in most browsers): the server checks it instead. */
  checked: boolean;
  ok: boolean;
  reasons: PhotoReason[];
  sharpness: number | null;
  brightness: number | null;
  width: number | null;
  height: number | null;
}

export const NOT_CHECKED: PhotoCheck = {
  checked: false, ok: true, reasons: [], sharpness: null, brightness: null, width: null, height: null,
};

/** RGBA -> 8-bit gray with Pillow's integer weights (ITU-R 601: 0.299, 0.587, 0.114), rounded the same way. */
export function toGray(rgba: Uint8ClampedArray | Uint8Array): Uint8Array {
  const out = new Uint8Array(rgba.length / 4);
  for (let i = 0, j = 0; j < out.length; i += 4, j += 1) {
    out[j] = (rgba[i] * 19595 + rgba[i + 1] * 38470 + rgba[i + 2] * 7471 + 0x8000) >> 16;
  }
  return out;
}

export function mean(gray: Uint8Array): number {
  let sum = 0;
  for (const v of gray) sum += v;
  return gray.length ? sum / gray.length : 0;
}

/** Pillow's ImageOps.autocontrast(cutoff=1): drop 1% of pixels at each end, stretch the rest to 0-255. */
export function autocontrast(gray: Uint8Array, cutoffPct: number = AUTOCONTRAST_CUTOFF_PCT): Uint8Array {
  const hist = new Array<number>(256).fill(0);
  for (const v of gray) hist[v] += 1;
  const cut = Math.floor((gray.length * cutoffPct) / 100);
  const trim = (order: number[]): void => {
    let left = cut;
    for (const i of order) {
      if (left <= 0) break;
      const take = Math.min(hist[i], left);
      hist[i] -= take;
      left -= take;
    }
  };
  const up = Array.from({ length: 256 }, (_, i) => i);
  trim(up);
  trim([...up].reverse());
  const lo = hist.findIndex((n) => n > 0);
  let hi = 255;
  while (hi > 0 && hist[hi] === 0) hi -= 1;
  if (lo < 0 || hi <= lo) return gray.slice();
  const scale = 255 / (hi - lo);
  const offset = -lo * scale;
  const lut = up.map((ix) => Math.min(255, Math.max(0, Math.trunc(ix * scale + offset))));
  return gray.map((v) => lut[v]);
}

/**
 * Variance of Pillow's 3x3 Laplacian (0 1 0 / 1 -4 1 / 0 1 0, offset 128, clipped to 0-255).
 * Like Pillow, the outer ring of pixels is copied through unfiltered.
 */
export function laplacianVariance(gray: Uint8Array, width: number, height: number): number {
  const n = width * height;
  if (n === 0) return 0;
  let sum = 0;
  let sum2 = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = y * width + x;
      let v = gray[i];
      if (y > 0 && y < height - 1 && x > 0 && x < width - 1) {
        const s = 128 + gray[i - width] + gray[i + width] + gray[i - 1] + gray[i + 1] - 4 * gray[i];
        v = s <= 0 ? 0 : s >= 255 ? 255 : Math.round(s);
      }
      sum += v;
      sum2 += v * v;
    }
  }
  const m = sum / n;
  return sum2 / n - m * m;
}

/** The server's three rules, in its order. `width`/`height` are the original photo's size. */
export function verdict(sharpness: number, brightness: number, width: number, height: number): PhotoCheck {
  const reasons: PhotoReason[] = [];
  if (sharpness < SHARPNESS_MIN) reasons.push("blurry");
  if (Math.min(width, height) < MIN_SHORT_SIDE_PX) reasons.push("too_small");
  if (brightness < DARK_MEAN_MAX) reasons.push("dark");
  return {
    checked: true,
    ok: reasons.length === 0,
    reasons,
    sharpness: Math.round(sharpness * 10) / 10,
    brightness: Math.round(brightness * 10) / 10,
    width,
    height,
  };
}

/** Score already-scaled RGBA pixels (MEASURE_WIDTH wide) for a photo whose original size was width x height. */
export function assessPixels(rgba: Uint8ClampedArray | Uint8Array, measuredWidth: number, measuredHeight: number,
  width: number, height: number): PhotoCheck {
  const gray = toGray(rgba);
  const sharp = laplacianVariance(autocontrast(gray), measuredWidth, measuredHeight);
  return verdict(sharp, mean(gray), width, height);
}

/**
 * Decode, scale to MEASURE_WIDTH on a canvas, and score. Never throws: anything the browser can't decode
 * (PDF, HEIC, a broken file) is NOT_CHECKED, and the server's own check still runs after upload.
 */
export async function checkPhoto(file: Blob): Promise<PhotoCheck> {
  if (!file.type.startsWith("image/") || typeof createImageBitmap !== "function") return NOT_CHECKED;
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    const { width, height } = bitmap;
    const mw = MEASURE_WIDTH;
    const mh = Math.max(1, Math.trunc((height * MEASURE_WIDTH) / width));
    const canvas = typeof OffscreenCanvas === "function" ? new OffscreenCanvas(mw, mh) : Object.assign(document.createElement("canvas"), { width: mw, height: mh });
    const ctx = canvas.getContext("2d", { willReadFrequently: true }) as CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D | null;
    if (!ctx) {
      bitmap.close();
      return NOT_CHECKED;
    }
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(bitmap, 0, 0, mw, mh);
    bitmap.close();
    return assessPixels(ctx.getImageData(0, 0, mw, mh).data, mw, mh, width, height);
  } catch {
    return NOT_CHECKED;
  }
}
