import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Lang } from "./api";
import { en, type Key, type Locale } from "./locales/en";

// English is always loaded. The others arrive, with their font, only when someone picks them.
const LOAD: Record<Exclude<Lang, "en">, () => Promise<Locale>> = {
  hi: async () => { await import("@fontsource-variable/anek-devanagari/wght.css"); return (await import("./locales/hi")).hi; },
  te: async () => { await import("@fontsource-variable/anek-telugu/wght.css"); return (await import("./locales/te")).te; },
  ta: async () => { await import("@fontsource-variable/anek-tamil/wght.css"); return (await import("./locales/ta")).ta; },
};
export const LANGUAGES: [Lang, string][] = [["en", "English"], ["hi", "हिन्दी"], ["te", "తెలుగు"], ["ta", "தமிழ்"]];
const INDIA = "Asia/Kolkata";

// The website always opens in English. Another language is used only after someone picks it in the menu.
const SAVED = "scamtrace.language";
function firstLanguage(): Lang {
  try { const saved = localStorage.getItem(SAVED); return LANGUAGES.find(([id]) => id === saved)?.[0] ?? "en"; } catch { return "en"; }
}

function useLanguage() {
  const [wanted, setWanted] = useState<Lang>(firstLanguage);
  const setLang = useCallback((lang: Lang) => { setWanted(lang); try { localStorage.setItem(SAVED, lang); } catch { /* private window */ } }, []);
  const [ready, setReady] = useState<{ lang: Lang; locale: Locale }>({ lang: "en", locale: en });
  useEffect(() => {
    let stale = false;
    (wanted === "en" ? Promise.resolve(en) : LOAD[wanted]()).then((locale) => { if (!stale) { setReady({ lang: wanted, locale }); document.documentElement.lang = wanted; } }).catch(() => {});
    return () => { stale = true; };
  }, [wanted]);

  const { lang, locale } = ready, region = `${lang}-IN`;
  const t = useCallback((key: Key, values: Record<string, string | number> = {}) => locale[key].replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? "")), [locale]);
  return useMemo(() => ({
    lang, setLang, t,
    number: (n: number) => n.toLocaleString("en-IN"),
    day: (iso: string) => new Date(iso + "T12:00:00+05:30").toLocaleDateString(region, { day: "numeric", month: "short", timeZone: INDIA }),
    clock: (iso: string) => new Date(iso).toLocaleTimeString(region, { hour: "numeric", minute: "2-digit", timeZone: INDIA }),
    full: (iso: string) => new Date(iso).toLocaleString(region, { dateStyle: "medium", timeStyle: "short", timeZone: INDIA }),
    weekday: (monday0: number) => new Date(Date.UTC(2026, 0, 5 + monday0, 12)).toLocaleDateString(region, { weekday: "short", timeZone: "UTC" }),
    ago: (iso: string) => {
      const minutes = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
      const format = new Intl.RelativeTimeFormat(region, { numeric: "auto" });
      return minutes < 60 ? format.format(-minutes, "minute") : minutes < 1440 ? format.format(-Math.round(minutes / 60), "hour") : format.format(-Math.round(minutes / 1440), "day");
    },
    problem: (e: unknown) => (e as Error).message === "offline" ? t("error.network") : (e as Error).message,
  }), [lang, region, setLang, t]);
}

const Context = createContext<ReturnType<typeof useLanguage>>(null!);
export const useI18n = () => useContext(Context);
export function I18n({ children }: { children: ReactNode }) { return <Context value={useLanguage()}>{children}</Context>; }
