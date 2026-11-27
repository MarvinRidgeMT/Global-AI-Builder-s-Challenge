// Fit uploads under the host's request-size limit before they leave the browser.
// Vercel Functions refuse request bodies over 4.5 MB with a plain-text 413 (FUNCTION_PAYLOAD_TOO_LARGE)
// before BillBack ever sees them, and phone photos are often 3-8 MB. So photos are re-encoded here as a
// smaller JPEG (orientation applied, metadata dropped, which also helps privacy); anything that can't be
// shrunk (a PDF, an image this browser can't decode) and is still too big gets a clear "too big" message.
// No imports, so `node --test lib/shrink.test.mjs` can run the plain functions.

/** Total request size we aim for: under Vercel's 4.5 MB, with room for the form's own bytes. */
export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024;
const FORM_OVERHEAD_BYTES = 32 * 1024;

/** Bytes each file may use when several go in one request (pages of one bill). */
export function perFileBudget(count: number, total: number = MAX_UPLOAD_BYTES): number {
  const n = Math.max(1, Math.floor(count));
  return Math.floor((total - FORM_OVERHEAD_BYTES * n) / n);
}

/** Scale so the longest edge is at most maxEdge; never upscale. */
export function scaledSize(width: number, height: number, maxEdge: number): { width: number; height: number } {
  const longest = Math.max(width, height);
  if (longest <= maxEdge) return { width, height };
  const k = maxEdge / longest;
  return { width: Math.max(1, Math.round(width * k)), height: Math.max(1, Math.round(height * k)) };
}

/** Tried in order until the photo fits. 2,400 px is still sharp enough for a bill's small print. */
export const SHRINK_STEPS: readonly { edge: number; quality: number }[] = [
  { edge: 2400, quality: 0.85 },
  { edge: 2000, quality: 0.8 },
  { edge: 1600, quality: 0.75 },
  { edge: 1280, quality: 0.7 },
];

export function isShrinkableImage(type: string, name: string): boolean {
  return /^image\/(jpeg|jpg|png|webp|heic|heif)$/i.test(type) || /\.(jpe?g|png|webp|heic|heif)$/i.test(name);
}

/** The file is too big to send and couldn't be made smaller (a PDF, or a photo this browser can't decode). */
export class FileTooLargeError extends Error {
  constructor() {
    super("too_large");
    this.name = "FileTooLargeError";
  }
}

/** Returns the file itself when it already fits; otherwise a smaller JPEG; throws FileTooLargeError if neither. */
export async function fitForUpload(file: File, budget: number = MAX_UPLOAD_BYTES): Promise<File> {
  if (file.size <= budget) return file;
  if (!isShrinkableImage(file.type, file.name) || typeof createImageBitmap !== "function") throw new FileTooLargeError();
  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new FileTooLargeError(); // e.g. HEIC in a browser that can't decode it
  }
  try {
    for (const step of SHRINK_STEPS) {
      const { width, height } = scaledSize(bitmap.width, bitmap.height, step.edge);
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      if (!ctx) break;
      ctx.drawImage(bitmap, 0, 0, width, height);
      const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", step.quality));
      if (blob && blob.size <= budget) {
        const base = file.name.replace(/\.[^.]+$/, "") || "bill";
        return new File([blob], `${base}.jpg`, { type: "image/jpeg", lastModified: file.lastModified });
      }
    }
  } finally {
    bitmap.close();
  }
  throw new FileTooLargeError();
}

/** Several pages in one request share the budget. */
export function fitAllForUpload(files: File[]): Promise<File[]> {
  const budget = perFileBudget(files.length);
  return Promise.all(files.map((f) => fitForUpload(f, budget)));
}
