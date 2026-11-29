// "I'm helping someone else" (helper / navigator mode): strings about the patient switch from "your" to "their".
// A message key `helper.<key>` replaces `<key>` while helper mode is on. No imports, so node --test can run it.

export const HELPER_PREFIX = "helper.";

/**
 * Which key to show in helper mode.
 * - The current language has a helper version: use it.
 * - The current language has neither version (a machine-translated preview falling back to English): use the
 *   English helper version, so the fallback English still says "their".
 * - Otherwise (the language has only the patient wording): keep it rather than mix in English.
 */
export function helperKeyFor(
  key: string,
  inLang: (k: string) => boolean,
  inEnglish: (k: string) => boolean,
): string {
  const helperKey = HELPER_PREFIX + key;
  if (inLang(helperKey)) return helperKey;
  if (!inLang(key) && inEnglish(helperKey)) return helperKey;
  return key;
}
