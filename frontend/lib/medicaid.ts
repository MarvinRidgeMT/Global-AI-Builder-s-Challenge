import { parseServiceDate } from "@/lib/deadline";
import { retroAlert, type RetroAlert } from "@/lib/medicaidDates";

export interface MedicaidReferral {
  state: string;
  adultFplMaxPercent: number;
  applyUrl: string;
  thresholdSourceUrl: string;
  checkedOn: string;
  /**
   * Who checked the federal retroactive-coverage change (OBBBA §71112, 42 U.S.C. §1396a(a)(34); CMS CIB 11/18/2025)
   * against the primary text, and on which day. Empty = the "apply before January 1, 2027" alert never shows.
   */
  retroVerifiedBy?: string;
}

// Deliberately narrow: states are added only after a current official source is opened.
const VERIFIED_REFERRALS: Record<string, MedicaidReferral> = {
  OH: {
    state: "Ohio",
    adultFplMaxPercent: 138,
    applyUrl: "https://medicaid.ohio.gov/families-and-individuals/coverage/01-how-to-apply",
    thresholdSourceUrl: "https://medicaid.ohio.gov/families-and-individuals/citizen-programs-and-initiatives/medicaid-group-viii",
    checkedOn: "2026-11-23",
    // TODO(B): confirm OBBBA §71112 text + CMS CIB 11/18/2025, then set e.g. "B, 2026-11-25".
    retroVerifiedBy: "",
  },
};

export function medicaidReferral(state: string, percentOfFpl: number): MedicaidReferral | null {
  const referral = VERIFIED_REFERRALS[state.toUpperCase()];
  return referral && Number.isFinite(percentOfFpl) && percentOfFpl <= referral.adultFplMaxPercent ? referral : null;
}

interface RetroAlertOptions {
  /** The bill's date of service as the patient confirmed it; null/unparseable = unknown (never asked for). */
  serviceDate?: string | null;
  /** Required: callers pass the browser's date (never read during server rendering). */
  today: Date;
  /** Fixture override for the /states preview only. The live app always uses the referral entry. */
  verifiedBy?: string;
}

/** The date alert for this referral, or null when there is no referral or nobody has verified the federal change. */
export function medicaidRetroAlert(
  state: string,
  percentOfFpl: number,
  { serviceDate = null, today, verifiedBy }: RetroAlertOptions,
): RetroAlert | null {
  const referral = medicaidReferral(state, percentOfFpl);
  if (!referral || !(verifiedBy ?? referral.retroVerifiedBy ?? "").trim()) return null;
  return retroAlert({ today, serviceDate: parseServiceDate(serviceDate), referralShown: true });
}

/** True when the "apply before January 1, 2027" alert shows (the follow-up kit adds one line for it). */
export function showsMedicaidDateAlert(
  state: string,
  percentOfFpl: number,
  options: Omit<RetroAlertOptions, "today"> & { today: Date | null },
): boolean {
  const { today } = options;
  return today !== null && medicaidRetroAlert(state, percentOfFpl, { ...options, today })?.kind === "apply_before_change";
}
