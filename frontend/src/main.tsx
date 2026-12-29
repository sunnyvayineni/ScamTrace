import { lazy, StrictMode, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Route, Routes, useLocation } from "react-router";
import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "./style.css";
import { session, type Session } from "./api";
import { Footer } from "./components/Footer";
import { Header, TabBar } from "./components/Header";
import { Says } from "./components/Mitra";
import { I18n, useI18n } from "./i18n";
import { Check } from "./pages/Check";

// The first page loads at once. The others load when opened, which keeps the start fast on slow phones.
const Live = lazy(() => import("./pages/Live").then((m) => ({ default: m.Live })));
const CampaignPage = lazy(() => import("./pages/CampaignPage").then((m) => ({ default: m.CampaignPage })));
const Learn = lazy(() => import("./pages/Learn").then((m) => ({ default: m.Learn })));
const Practice = lazy(() => import("./pages/Practice").then((m) => ({ default: m.Practice })));
const About = lazy(() => import("./pages/About").then((m) => ({ default: m.About })));
const Developers = lazy(() => import("./pages/Developers").then((m) => ({ default: m.Developers })));
const Account = lazy(() => import("./pages/Account").then((m) => ({ default: m.Account })));
const Review = lazy(() => import("./pages/Review").then((m) => ({ default: m.Review })));
const TITLES = { "/live": "nav.live", "/learn": "nav.learn", "/practice": "nav.practice", "/about": "nav.about", "/developers": "nav.developers", "/account": "nav.account", "/review": "nav.review" } as const;

function App() {
  const { t } = useI18n();
  const [user, setUserState] = useState<Session | null>(session.read);
  const setUser = (value: Session | null) => { session.write(value); setUserState(value); };
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  useEffect(() => { const key = TITLES[`/${pathname.split("/")[1]}` as keyof typeof TITLES]; document.title = `${key ? t(key) : t("home.title")} | ScamTrace`; }, [pathname, t]);
  return (
    <>
      <Header user={user} />
      <Suspense fallback={<main className="wrap band" />}>
        <Routes>
          <Route path="/" element={<Check />} /><Route path="/live" element={<Live />} /><Route path="/campaigns/:id" element={<CampaignPage />} /><Route path="/learn" element={<Learn />} /><Route path="/learn/:id" element={<Learn />} />
          <Route path="/practice" element={<Practice />} /><Route path="/about" element={<About />} /><Route path="/developers" element={<Developers />} /><Route path="/account" element={<Account user={user} setUser={setUser} />} /><Route path="/review" element={<Review />} />
          <Route path="*" element={<main id="main" className="wrap band"><h1>{t("error.title")}</h1><Says pose="careful" size={200}>{t("error.say")}</Says><Link to="/">{t("error.home")}</Link></main>} />
        </Routes>
      </Suspense>
      <Footer /><TabBar />
    </>
  );
}

if ("serviceWorker" in navigator && import.meta.env.PROD) navigator.serviceWorker.register("/sw.js").catch(() => {});
createRoot(document.getElementById("root")!).render(<StrictMode><BrowserRouter><I18n><App /></I18n></BrowserRouter></StrictMode>);
