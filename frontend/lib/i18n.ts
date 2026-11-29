"use client";

import {
  createContext,
  createElement,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import en from "@/messages/en.json";
import es from "@/messages/es.json";
import vi from "@/messages/vi.json";
import zhCN from "@/messages/zh-CN.json";
import tl from "@/messages/tl.json";
import { helperKeyFor } from "./helperVoice";

export type Lang = "en" | "es" | "vi" | "zh-CN" | "tl";
export type MessageKey = keyof typeof en;
export type Translate = (key: MessageKey, vars?: Record<string, string | number>) => string;

// EN/ES remain complete and human-reviewed. New locales are intentionally partial machine translations;
// untranslated keys fall back to English and the UI always discloses that limitation.
const MESSAGES: Record<Lang, Partial<Record<MessageKey, string>>> = { en, es, vi, "zh-CN": zhCN, tl };
const MACHINE_TRANSLATED = new Set<Lang>(["vi", "zh-CN", "tl"]);

export const LANGUAGE_OPTIONS: readonly { code: Lang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "es", label: "Español" },
  { code: "vi", label: "Tiếng Việt" },
  { code: "zh-CN", label: "简体中文" },
  { code: "tl", label: "Tagalog" },
];

interface I18nValue {
  lang: Lang;
  setLang: (lang: Lang) => void;
  machineTranslated: boolean;
  t: Translate;
}

const I18nContext = createContext<I18nValue | null>(null);

interface I18nProviderProps {
  children: ReactNode;
  initialLang?: Lang;
  /** False for a nested provider (the /states page shows EN and ES side by side): leave <html lang> and the title alone. */
  syncDocument?: boolean;
}

export function I18nProvider({ children, initialLang = "en", syncDocument = true }: I18nProviderProps) {
  // Not persisted: nothing about the patient is stored, including language.
  const [lang, setLang] = useState<Lang>(initialLang);

  useEffect(() => {
    if (!syncDocument) return;
    document.documentElement.lang = lang;
    document.title = MESSAGES[lang]["meta.title"] ?? en["meta.title"];
  }, [lang, syncDocument]);

  const t = useCallback<Translate>(
    (key, vars) => {
      const template = MESSAGES[lang][key] ?? en[key] ?? key;
      if (!vars) return template;
      return template.replace(/\{(\w+)\}/g, (match, name: string) =>
        name in vars ? String(vars[name]) : match,
      );
    },
    [lang],
  );

  const value = useMemo(
    () => ({ lang, setLang, machineTranslated: MACHINE_TRANSLATED.has(lang), t }),
    [lang, t],
  );

  return createElement(I18nContext.Provider, { value }, children);
}

/** A message in a given language, outside the page's own language (falls back to English like t). */
export function messageIn(lang: Lang, key: MessageKey, vars?: Record<string, string | number>): string {
  const template = MESSAGES[lang][key] ?? en[key] ?? key;
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) => (name in vars ? String(vars[name]) : match));
}

export function useI18n(): I18nValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside <I18nProvider>");
  return ctx;
}

export function useT(): Translate {
  return useI18n().t;
}

/**
 * "I'm helping someone else": inside this provider, strings about the patient use their `helper.` version
 * ("People in their household", "Their deadline"). Off: the provider passes everything through unchanged.
 */
export function HelperVoice({ on, children }: { on: boolean; children: ReactNode }) {
  const parent = useI18n();
  const value = useMemo<I18nValue>(() => {
    if (!on) return parent;
    const catalog = MESSAGES[parent.lang];
    const inLang = (k: string) => (catalog as Record<string, string | undefined>)[k] !== undefined;
    const inEnglish = (k: string) => (en as Record<string, string | undefined>)[k] !== undefined;
    const t: Translate = (key, vars) => parent.t(helperKeyFor(key, inLang, inEnglish) as MessageKey, vars);
    return { ...parent, t };
  }, [on, parent]);
  return createElement(I18nContext.Provider, { value }, children);
}
