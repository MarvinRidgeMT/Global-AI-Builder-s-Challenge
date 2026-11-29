"use client";

import { useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { helpLink, mailtoHref, smsHref } from "@/lib/askHelp";
import { messageIn, useI18n } from "@/lib/i18n";

type MessageLang = "en" | "es";

/**
 * "Ask someone to help me": a ready message (English or Spanish) with a link that opens BillBack in helper mode.
 * The person sends it themselves through the phone's share sheet, a text, an email, or by copying it.
 * Nothing is stored and BillBack makes no request: the message holds no bill details, only the link.
 */
export function AskForHelp() {
  const { t, lang } = useI18n();
  const [open, setOpen] = useState(false);
  const [messageLang, setMessageLang] = useState<MessageLang>(lang === "es" ? "es" : "en");
  const [copy, setCopy] = useState<"idle" | "copied" | "failed">("idle");
  const id = useId();

  if (!open) {
    return (
      <div className="ask-help">
        <Button variant="ghost" onClick={() => setOpen(true)} aria-expanded={false}>
          {t("askhelp.button")}
        </Button>
      </div>
    );
  }

  // Rendered only after a click, so window and navigator are always there.
  const link = helpLink(window.location.origin);
  const message = messageIn(messageLang, "askhelp.message", { link });
  const subject = messageIn(messageLang, "askhelp.email_subject");
  const canShare = typeof navigator.share === "function";

  async function share() {
    try {
      await navigator.share({ title: subject, text: message });
    } catch {
      // The person closed the share sheet: nothing to do.
    }
  }

  async function copyMessage() {
    try {
      await navigator.clipboard.writeText(message);
      setCopy("copied");
    } catch {
      setCopy("failed");
    }
  }

  return (
    <section className="extra-box ask-help-panel" id={`${id}-panel`} aria-labelledby={`${id}-title`}>
      <h3 className="extra-title" id={`${id}-title`} tabIndex={-1} ref={(el) => el?.focus()}>
        {t("askhelp.title")}
      </h3>
      <p>{t("askhelp.sub")}</p>
      <fieldset className="ask-help-lang">
        <legend>{t("askhelp.lang_label")}</legend>
        {(["en", "es"] as const).map((code) => (
          <label key={code}>
            <input
              type="radio"
              name={`${id}-lang`}
              value={code}
              checked={messageLang === code}
              onChange={() => {
                setMessageLang(code);
                setCopy("idle");
              }}
            />{" "}
            {code === "en" ? "English" : "Español"}
          </label>
        ))}
      </fieldset>
      <label className="ask-help-label" htmlFor={`${id}-message`}>{t("askhelp.label")}</label>
      <textarea id={`${id}-message`} className="ask-help-message" readOnly rows={4} value={message} lang={messageLang} />
      <div className="btn-row">
        {canShare && (
          <Button variant="coral" onClick={share}>
            {t("askhelp.share")}
          </Button>
        )}
        <Button variant={canShare ? "ghost" : "coral"} onClick={copyMessage}>
          {t("askhelp.copy")}
        </Button>
        <a className="text-link" href={smsHref(message)}>{t("askhelp.text")}</a>
        <a className="text-link" href={mailtoHref(subject, message)}>{t("askhelp.email")}</a>
      </div>
      {copy === "copied" && (
        <StatusBanner variant="success" title={t("askhelp.copied_title")}>
          <p>{t("askhelp.copied")}</p>
        </StatusBanner>
      )}
      {copy === "failed" && (
        <StatusBanner variant="warning" title={t("askhelp.copy_failed_title")}>
          <p>{t("askhelp.copy_failed")}</p>
        </StatusBanner>
      )}
      <p className="ask-help-note">{t("askhelp.privacy")}</p>
      <Button variant="ghost" onClick={() => setOpen(false)}>
        {t("askhelp.close")}
      </Button>
    </section>
  );
}
