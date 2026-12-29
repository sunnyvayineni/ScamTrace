import { Globe, Menu, Moon, PhoneCall, Radio, GraduationCap, ScanSearch, Sun, Swords, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation } from "react-router";
import type { Session } from "../api";
import { LANGUAGES, useI18n } from "../i18n";
import type { Key } from "../locales/en";
import { Logo } from "./Logo";

const LINKS: [string, Key][] = [["/", "nav.check"], ["/live", "nav.live"], ["/learn", "nav.learn"], ["/practice", "nav.practice"], ["/about", "nav.about"]];

function useTheme() {
  const [dark, setDark] = useState(() => {
    try { const saved = localStorage.getItem("scamtrace.theme"); if (saved) return saved === "dark"; } catch { /* private window */ }
    return matchMedia("(prefers-color-scheme: dark)").matches;
  });
  useEffect(() => { document.documentElement.dataset.theme = dark ? "dark" : "light"; }, [dark]);
  return { dark, flip: () => setDark((d) => { try { localStorage.setItem("scamtrace.theme", d ? "light" : "dark"); } catch { /* private window */ } return !d; }) };
}

export function Header({ user }: { user: Session | null }) {
  const { t, lang, setLang } = useI18n();
  const { dark, flip } = useTheme();
  const [open, setOpen] = useState<"menu" | "lang" | null>(null);
  const bar = useRef<HTMLElement>(null);
  const { pathname } = useLocation();
  useEffect(() => setOpen(null), [pathname]);
  useEffect(() => {
    if (!open) return;
    const close = (e: Event) => { if (e instanceof KeyboardEvent ? e.key === "Escape" : !bar.current?.contains(e.target as Node)) setOpen(null); };
    document.addEventListener("keydown", close); document.addEventListener("pointerdown", close);
    return () => { document.removeEventListener("keydown", close); document.removeEventListener("pointerdown", close); };
  }, [open]);
  const extra: [string, Key][] = [["/developers", "nav.developers"], ["/account", "nav.account"], ...(user?.role === "moderator" ? [["/review", "nav.review"] as [string, Key]] : [])];

  return (
    <header ref={bar} className="topbar">
      <a className="skip" href="#main">{t("nav.skip")}</a>
      <div className="wrap">
        <Link to="/" aria-label="ScamTrace"><Logo /></Link>
        <nav className="links" aria-label={t("nav.menu")}>{LINKS.map(([to, key]) => <NavLink key={to} to={to} end={to === "/"}>{t(key)}</NavLink>)}</nav>
        <div className="tools">
          <a className="helpline" href="tel:1930" aria-label={t("nav.lost")}><PhoneCall size={18} aria-hidden="true" /><span className="long">{t("nav.lost")}</span><span className="brief">1930</span></a>
          <div className="pop">
            <button className="tool" aria-expanded={open === "lang"} aria-label={t("nav.language")} onClick={() => setOpen(open === "lang" ? null : "lang")}><Globe size={20} aria-hidden="true" /><span className="long">{LANGUAGES.find(([id]) => id === lang)![1]}</span></button>
            {open === "lang" && <ul className="menu">{LANGUAGES.map(([id, name]) => <li key={id}><button lang={id} aria-current={id === lang} onClick={() => { setLang(id); setOpen(null); }}>{name}</button></li>)}</ul>}
          </div>
          <button className="tool" onClick={flip} aria-label={t(dark ? "nav.light" : "nav.dark")} title={t(dark ? "nav.light" : "nav.dark")}>{dark ? <Sun size={20} /> : <Moon size={20} />}</button>
          <div className="pop">
            <button className="tool" aria-expanded={open === "menu"} aria-label={t(open === "menu" ? "nav.close" : "nav.menu")} onClick={() => setOpen(open === "menu" ? null : "menu")}>{open === "menu" ? <X size={22} /> : <Menu size={22} />}</button>
            {open === "menu" && <ul className="menu">{[...LINKS, ...extra].map(([to, key], i) => <li key={to} className={i < LINKS.length ? "small-only" : undefined}><NavLink to={to} end={to === "/"}>{t(key)}</NavLink></li>)}</ul>}
          </div>
        </div>
      </div>
    </header>
  );
}

/** On phones the main places sit at the bottom, within reach of a thumb. */
export function TabBar() {
  const { t } = useI18n();
  const tabs = [["/", "nav.short.check", ScanSearch], ["/live", "nav.short.live", Radio], ["/learn", "nav.learn", GraduationCap], ["/practice", "nav.practice", Swords]] as const;
  return <nav className="tabbar" aria-label={t("nav.menu")}>{tabs.map(([to, key, Icon]) => <NavLink key={to} to={to} end={to === "/"}><Icon size={22} strokeWidth={1.9} aria-hidden="true" />{t(key)}</NavLink>)}</nav>;
}
