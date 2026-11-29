"use client";

import Link from "next/link";
import { useEffect } from "react";
import { ExternalLink, Printer } from "lucide-react";
import { Footer } from "@/components/Footer";
import { LanguageMenu } from "@/components/LanguageMenu";
import { TranslationNotice } from "@/components/TranslationNotice";
import { Button } from "@/components/ui/button";
import { I18nProvider, useI18n, type MessageKey } from "@/lib/i18n";
import { ACCURACY, BATCH_ROUTE, FEEDBACK_EMAIL } from "@/lib/navigatorsFacts";

const DOLLAR_FOR_URL = "https://dollarfor.org"; // the same free-help link as the app's "not listed" path
const STEPS: [MessageKey, MessageKey][] = [
  ["how.1_title", "how.1_body"],
  ["how.2_title", "how.2_body"],
  ["how.3_title", "how.3_body"],
];

function Body() {
  const { t, lang } = useI18n();

  // This page keeps its own title (the provider would set the app's main title), and still sets <html lang>.
  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = t("navigators.meta_title");
  }, [lang, t]);
  const external = { target: "_blank", rel: "noopener noreferrer" } as const;
  const newTab = <span className="sr-only"> {t("result.new_tab")}</span>;

  return (
    <>
      <header className="nav navigators-nav">
        <Link className="logo" href="/">BILLBACK</Link>
        <nav className="nav-links" aria-label="BillBack">
          <LanguageMenu />
        </nav>
      </header>
      <main className="navigators-page" id="main">
        <TranslationNotice />
        <h1>{t("navigators.title")}</h1>
        <p className="sub">{t("navigators.sub")}</p>
        <div className="btn-row navigators-actions">
          <Button variant="coral" onClick={() => window.print()}>
            <Printer aria-hidden="true" />
            {t("navigators.print")}
          </Button>
          <Link className="text-link navigators-open" href="/">{t("navigators.open_app")}</Link>
        </div>

        <section aria-labelledby="nv-what">
          <h2 id="nv-what">{t("navigators.what_title")}</h2>
          <ol className="navigators-steps">
            {STEPS.map(([title, body]) => (
              <li key={title}>
                <strong>{t(title)}.</strong> {t(body)}
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="nv-not">
          <h2 id="nv-not">{t("navigators.not_title")}</h2>
          <ul>
            <li>{t("navigators.not_decide")} {t("result.fine")}</li>
            <li>{t("navigators.not_submit")}</li>
            <li>{t("navigators.not_store")}</li>
          </ul>
        </section>

        <section aria-labelledby="nv-several">
          <h2 id="nv-several">{t("navigators.several_title")}</h2>
          <p>{t("navigators.several_body", { toggle: t("navigator.toggle") })}</p>
          <p>{t("navigator.memory_note")}</p>
          <p className="mb-0">
            {BATCH_ROUTE ? <Link className="text-link" href={BATCH_ROUTE}>{t("navigators.batch_link")}</Link> : t("navigators.batch_how", { toggle: t("navigator.toggle"), open: t("batch.open") })}
          </p>
        </section>

        <section aria-labelledby="nv-bring">
          <h2 id="nv-bring">{t("navigators.bring_title")}</h2>
          <ul>
            <li>{t("navigators.bring_bill")}</li>
            <li>{t("navigators.bring_household")}</li>
            <li>{t("navigators.bring_income")}</li>
          </ul>
        </section>

        <section aria-labelledby="nv-lang">
          <h2 id="nv-lang">{t("navigators.lang_title")}</h2>
          <p>{t("navigators.lang_body")} {t("navigators.lang_ai")}</p>
          <p className="mb-0">{t("language.letters_notice")}</p>
        </section>

        <section aria-labelledby="nv-acc">
          <h2 id="nv-acc">{t("navigators.acc_title")}</h2>
          <p>{t("navigators.acc_intro")}</p>
          <ul>
            {ACCURACY.map((fact) => (
              <li key={fact.key}>{t(fact.key, { value: fact.value })}</li>
            ))}
          </ul>
          <p>{t("navigators.acc_confirm")}</p>
          <p className="navigators-fine mb-0">{t("result.fine")}</p>
        </section>

        <section aria-labelledby="nv-help">
          <h2 id="nv-help">{t("navigators.help_title")}</h2>
          <ul>
            <li>{t("notlisted.find_call")}</li>
            <li>
              {t("notlisted.dollarfor_body")}{" "}
              <a className="text-link" href={DOLLAR_FOR_URL} {...external}>
                {t("notlisted.dollarfor_link")} <span className="print-url">(dollarfor.org)</span>
                <ExternalLink aria-hidden="true" size={14} className="inline-icon" />
                {newTab}
              </a>
            </li>
          </ul>
        </section>

        <section aria-labelledby="nv-feedback">
          <h2 id="nv-feedback">{t("navigators.feedback_title")}</h2>
          <p className="mb-0">
            {FEEDBACK_EMAIL ? (
              <a className="text-link" href={`mailto:${FEEDBACK_EMAIL}?subject=${encodeURIComponent("BillBack for navigators")}`}>
                {t("navigators.feedback_link")} <span className="print-url">({FEEDBACK_EMAIL})</span>
              </a>
            ) : (
              t("navigators.feedback_soon")
            )}
          </p>
        </section>
      </main>
      <Footer />
    </>
  );
}

export function NavigatorsPage() {
  return (
    <I18nProvider syncDocument={false}>
      <Body />
    </I18nProvider>
  );
}
