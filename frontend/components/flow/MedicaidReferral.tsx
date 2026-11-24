"use client";

import { useId, useSyncExternalStore } from "react";
import { CalendarPlus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { medicaidReferral, medicaidRetroAlert, type MedicaidReferral as Referral } from "@/lib/medicaid";
import { buildMedicaidReminderIcs, medicaidReminderDate } from "@/lib/medicaidDates";
import { useT, type Translate } from "@/lib/i18n";

const CMS_RETROACTIVE_SOURCE = "https://www.medicaid.gov/federal-policy-guidance/downloads/cib11182025.pdf";
const HEALTHCARE_GOV = "https://www.healthcare.gov/medicaid-chip/";
const BENEFITS_GOV = "https://www.usa.gov/benefit-finder";

interface MedicaidReferralProps {
  state: string;
  percentOfFpl: number;
  /** The bill's date of service, if the bill reader returned one. Never asked for just for this. */
  serviceDate?: string | null;
  /** Injected only by the /states preview; the live app uses today's date. */
  today?: Date;
  /** Fixture-only verified flag for the /states preview. */
  previewVerifiedBy?: string;
}

const noSubscribe = () => () => {};
const todayKey = () => {
  const d = new Date();
  return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
};

/** Today in the browser, or null while rendering on the server (so the alert never depends on the server's clock). */
export function useBrowserToday(): Date | null {
  const key = useSyncExternalStore(noSubscribe, todayKey, () => null);
  if (!key) return null;
  const [y, m, d] = key.split("-").map(Number);
  return new Date(y, m - 1, d, 12);
}

/** Built in the browser and handed to the patient as a file. No server call; nothing is saved. */
function downloadReminder(referral: Referral, t: Translate, today: Date) {
  const ics = buildMedicaidReminderIcs({
    reminder: medicaidReminderDate(today),
    summary: t("medicaid.reminder_summary"),
    description: t("medicaid.reminder_description", { state: referral.state, url: referral.applyUrl }),
  });
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "BillBack-medicaid-reminder.ics";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function MedicaidReferral({ state, percentOfFpl, serviceDate = null, today, previewVerifiedBy }: MedicaidReferralProps) {
  const t = useT();
  const titleId = useId();
  const browserToday = useBrowserToday();
  const referral = medicaidReferral(state, percentOfFpl);
  if (!referral) return null;
  const now = today ?? browserToday;
  const alert = now ? medicaidRetroAlert(state, percentOfFpl, { serviceDate, today: now, verifiedBy: previewVerifiedBy }) : null;
  const due = now !== null && alert?.kind === "apply_before_change";

  return (
    <section className="medicaid-referral" aria-labelledby={titleId}>
      <h2 id={titleId}>{t("medicaid.title")}</h2>
      {due && (
        <StatusBanner
          variant="warning"
          className="medicaid-deadline"
          title={t("medicaid.deadline_title")}
          actions={
            <Button variant="ghost" onClick={() => downloadReminder(referral, t, now)}>
              <CalendarPlus aria-hidden="true" />
              {t("medicaid.reminder_button")}
            </Button>
          }
        >
          <p>{t("medicaid.deadline_body")}</p>
          <p className="medicaid-days-left">
            {alert.daysLeft === 1 ? t("medicaid.days_left_one") : t("medicaid.days_left", { n: alert.daysLeft })}
          </p>
        </StatusBanner>
      )}
      <p>{t("medicaid.lead", { state: referral.state, pct: referral.adultFplMaxPercent })}</p>
      <p>{t("medicaid.retroactive")}</p>
      <p className="disclaimer">{t("medicaid.change_2027")}</p>
      <p className="disclaimer">{t("medicaid.not_decision")}</p>
      <div className="medicaid-links">
        <a className="text-link" href={referral.applyUrl} target="_blank" rel="noopener noreferrer">{t("medicaid.apply", { state: referral.state })}</a>
        <a className="text-link" href={HEALTHCARE_GOV} target="_blank" rel="noopener noreferrer">HealthCare.gov</a>
        <a className="text-link" href={BENEFITS_GOV} target="_blank" rel="noopener noreferrer">Benefits.gov / USA.gov</a>
        <a className="text-link" href={CMS_RETROACTIVE_SOURCE} target="_blank" rel="noopener noreferrer">{t("medicaid.federal_source")}</a>
      </div>
    </section>
  );
}
