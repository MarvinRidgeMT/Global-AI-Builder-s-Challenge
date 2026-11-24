// Medicaid retroactive-coverage date math (OBBBA §71112, amending 42 U.S.C. §1396a(a)(34); CMS CIB 11/18/2025).
// Plain date arithmetic in the browser: nothing is sent or stored. Information only; it never changes the result.

/** Applications on or after this day get the shorter federal look-back (1 month expansion adults, 2 months others). */
export const RETRO_CHANGE_DATE = "2027-01-01";
/** Current federal rule: up to 3 months before the application month. */
export const CURRENT_LOOKBACK_MONTHS = 3;
/** Latest reminder day, so there is still time to apply before the change. */
export const REMINDER_LATEST = "2026-12-22";
const REMINDER_LEAD_DAYS = 7;

const DAY_MS = 86_400_000;

// Same conventions as lib/deadline.ts (kept local: these lib files are tested with plain `node --test`).
function todayUtc(now: Date): Date {
  return new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
}
function addDays(date: Date, days: number): Date {
  return new Date(date.getTime() + days * DAY_MS);
}
function icsDate(d: Date): string {
  return d.toISOString().slice(0, 10).replace(/-/g, "");
}
function icsText(s: string): string {
  return s.replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
}

function isoUtc(iso: string): Date {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}

const CHANGE_DAY = isoUtc(RETRO_CHANGE_DATE);
const REMINDER_LATEST_DAY = isoUtc(REMINDER_LATEST);

export type RetroAlertKind = "apply_before_change" | "service_outside_window" | "after_change";

export interface RetroAlert {
  kind: RetroAlertKind;
  /** Whole days until January 1, 2027 (Dec 31 = 1; 0 on or after the change). */
  daysLeft: number;
}

export interface RetroAlertInput {
  today: Date;
  /** The bill's date of service (UTC midnight), or null when the bill reader did not return one. */
  serviceDate: Date | null;
  /** True only where the Medicaid referral already shows. */
  referralShown: boolean;
}

/** First day (UTC) of the month `months` before the application month. */
export function lookbackStart(applicationMonth: Date, months: number): Date {
  return new Date(Date.UTC(applicationMonth.getUTCFullYear(), applicationMonth.getUTCMonth() - months, 1));
}

/**
 * apply_before_change: an application this month, under today's 3-month rule, could still cover this bill.
 * service_outside_window: the visit is older than today's window. The caller shows nothing (never alarm the patient).
 * after_change: on or after January 1, 2027. The caller falls back to the neutral text.
 */
export function retroAlert({ today, serviceDate, referralShown }: RetroAlertInput): RetroAlert | null {
  if (!referralShown) return null;
  const day = todayUtc(today);
  const daysLeft = Math.max(0, Math.round((CHANGE_DAY.getTime() - day.getTime()) / DAY_MS));
  if (day.getTime() >= CHANGE_DAY.getTime()) return { kind: "after_change", daysLeft: 0 };
  if (serviceDate && serviceDate.getTime() < lookbackStart(day, CURRENT_LOOKBACK_MONTHS).getTime()) {
    return { kind: "service_outside_window", daysLeft };
  }
  return { kind: "apply_before_change", daysLeft };
}

/** A week from today or December 22, 2026, whichever is earlier, but never before today. */
export function medicaidReminderDate(today: Date): Date {
  const day = todayUtc(today);
  const weekOut = addDays(day, REMINDER_LEAD_DAYS);
  const pick = weekOut.getTime() < REMINDER_LATEST_DAY.getTime() ? weekOut : REMINDER_LATEST_DAY;
  return pick.getTime() < day.getTime() ? day : pick;
}

export interface MedicaidReminderInput {
  reminder: Date;
  summary: string;
  description: string;
  now?: Date;
}

/** One all-day event. CRLF line endings, as RFC 5545 requires. */
export function buildMedicaidReminderIcs({ reminder, summary, description, now = new Date() }: MedicaidReminderInput): string {
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//BillBack//Medicaid reminder//EN",
    "CALSCALE:GREGORIAN",
    "BEGIN:VEVENT",
    `UID:billback-medicaid-${icsDate(reminder)}@billback`,
    `DTSTAMP:${stamp}`,
    `DTSTART;VALUE=DATE:${icsDate(reminder)}`,
    `DTEND;VALUE=DATE:${icsDate(addDays(reminder, 1))}`,
    `SUMMARY:${icsText(summary)}`,
    `DESCRIPTION:${icsText(description)}`,
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ].join("\r\n");
}
