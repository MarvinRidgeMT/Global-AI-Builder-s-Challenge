/** Normalize a user-entered calendar date without crossing time zones. */
export function parseCalendarDate(value: string): string | null {
  const trimmed = value.trim();
  const iso = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(trimmed);
  const us = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(trimmed);
  const named = /^([A-Za-z]{3,9})\s+(\d{1,2}),\s*(\d{4})$/.exec(trimmed);
  const monthNames = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const namedMonth = named ? monthNames.indexOf(named[1].slice(0, 3).toLowerCase()) + 1 : 0;
  const parts = iso
    ? [iso[1], iso[2], iso[3]]
    : us
      ? [us[3], us[1], us[2]]
      : named && namedMonth > 0
        ? [named[3], String(namedMonth), named[2]]
        : null;
  if (!parts) return null;
  const [yearText, monthText, dayText] = parts;
  const year = Number(yearText);
  const month = Number(monthText);
  const day = Number(dayText);
  const check = new Date(Date.UTC(year, month - 1, day));
  if (
    check.getUTCFullYear() !== year ||
    check.getUTCMonth() !== month - 1 ||
    check.getUTCDate() !== day
  ) return null;
  return `${yearText.padStart(4, "0")}-${monthText.padStart(2, "0")}-${dayText.padStart(2, "0")}`;
}

export function normalizeCalendarDate(value: string): string {
  return parseCalendarDate(value) ?? value;
}
