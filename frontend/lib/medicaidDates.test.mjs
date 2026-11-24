// Run: node --test frontend/lib/medicaidDates.test.mjs   (Node 23.6+ strips the TypeScript types)
// Every date is injected; nothing here reads the real clock.
import assert from "node:assert/strict";
import test from "node:test";
import {
  RETRO_CHANGE_DATE,
  buildMedicaidReminderIcs,
  lookbackStart,
  medicaidReminderDate,
  retroAlert,
} from "./medicaidDates.ts";

const iso = (d) => d.toISOString().slice(0, 10);
const local = (y, m, d) => new Date(y, m - 1, d, 12); // local noon, like the deadline tests
const utc = (y, m, d) => new Date(Date.UTC(y, m - 1, d));

test("the change date is January 1, 2027", () => {
  assert.equal(RETRO_CHANGE_DATE, "2027-01-01");
});

test("lookbackStart: first day of the month N months before, across years and month lengths", () => {
  assert.equal(iso(lookbackStart(utc(2026, 11, 24), 3)), "2026-08-01");
  assert.equal(iso(lookbackStart(utc(2026, 1, 15), 3)), "2025-10-01");
  assert.equal(iso(lookbackStart(utc(2026, 3, 31), 3)), "2025-12-01");
  assert.equal(iso(lookbackStart(utc(2028, 5, 31), 3)), "2028-02-01");
  assert.equal(iso(lookbackStart(utc(2028, 2, 29), 1)), "2028-01-01");
  assert.equal(iso(lookbackStart(utc(2026, 11, 1), 0)), "2026-11-01");
});

test("Dec 31, 2026 still shows the alert with 1 day left; Jan 1, 2027 falls back", () => {
  assert.deepEqual(retroAlert({ today: local(2026, 12, 31), serviceDate: null, referralShown: true }), {
    kind: "apply_before_change",
    daysLeft: 1,
  });
  assert.deepEqual(retroAlert({ today: local(2027, 1, 1), serviceDate: null, referralShown: true }), {
    kind: "after_change",
    daysLeft: 0,
  });
  assert.equal(retroAlert({ today: local(2027, 6, 1), serviceDate: utc(2027, 5, 1), referralShown: true }).kind, "after_change");
});

test("days left count to January 1, 2027", () => {
  assert.equal(retroAlert({ today: local(2026, 11, 24), serviceDate: null, referralShown: true }).daysLeft, 38);
  assert.equal(retroAlert({ today: local(2026, 1, 1), serviceDate: null, referralShown: true }).daysLeft, 365);
});

test("service date exactly at the window start is covered; one day before is not", () => {
  const today = local(2026, 11, 24); // window starts Aug 1, 2026
  assert.equal(retroAlert({ today, serviceDate: utc(2026, 8, 1), referralShown: true }).kind, "apply_before_change");
  assert.equal(retroAlert({ today, serviceDate: utc(2026, 7, 31), referralShown: true }).kind, "service_outside_window");
});

test("window edges across a year and a short month", () => {
  const march31 = local(2026, 3, 31); // window starts Dec 1, 2025
  assert.equal(retroAlert({ today: march31, serviceDate: utc(2025, 12, 1), referralShown: true }).kind, "apply_before_change");
  assert.equal(retroAlert({ today: march31, serviceDate: utc(2025, 11, 30), referralShown: true }).kind, "service_outside_window");
  const dec31 = local(2026, 12, 31); // window starts Sep 1, 2026
  assert.equal(retroAlert({ today: dec31, serviceDate: utc(2026, 9, 1), referralShown: true }).kind, "apply_before_change");
  assert.equal(retroAlert({ today: dec31, serviceDate: utc(2026, 8, 31), referralShown: true }).kind, "service_outside_window");
});

test("unknown or future service date shows the alert", () => {
  const today = local(2026, 11, 24);
  assert.equal(retroAlert({ today, serviceDate: null, referralShown: true }).kind, "apply_before_change");
  assert.equal(retroAlert({ today, serviceDate: utc(2026, 12, 5), referralShown: true }).kind, "apply_before_change");
});

test("no referral, no alert", () => {
  assert.equal(retroAlert({ today: local(2026, 11, 24), serviceDate: null, referralShown: false }), null);
  assert.equal(retroAlert({ today: local(2027, 2, 1), serviceDate: null, referralShown: false }), null);
});

test("reminder: 7 days out or Dec 22, 2026, whichever is earlier, never in the past", () => {
  assert.equal(iso(medicaidReminderDate(local(2026, 11, 24))), "2026-12-01");
  assert.equal(iso(medicaidReminderDate(local(2026, 12, 14))), "2026-12-21");
  assert.equal(iso(medicaidReminderDate(local(2026, 12, 15))), "2026-12-22");
  assert.equal(iso(medicaidReminderDate(local(2026, 12, 20))), "2026-12-22");
  assert.equal(iso(medicaidReminderDate(local(2026, 12, 28))), "2026-12-28");
});

test("reminder .ics has one all-day event with escaped text and CRLF", () => {
  const ics = buildMedicaidReminderIcs({
    reminder: utc(2026, 12, 1),
    summary: "Apply for Medicaid before January 1, 2027",
    description: "Ohio: apply online; ask about retroactive coverage",
    now: local(2026, 11, 24),
  });
  assert.equal((ics.match(/BEGIN:VEVENT/g) ?? []).length, 1);
  assert.ok(ics.includes("DTSTART;VALUE=DATE:20261201"));
  assert.ok(ics.includes("DTEND;VALUE=DATE:20261202"));
  assert.ok(ics.includes("SUMMARY:Apply for Medicaid before January 1\\, 2027"));
  assert.ok(ics.includes("Ohio: apply online\\; ask about retroactive coverage"));
  assert.ok(ics.includes("\r\n"));
  assert.ok(ics.startsWith("BEGIN:VCALENDAR"));
});
