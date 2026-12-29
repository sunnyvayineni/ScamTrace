import { ArrowRight, ClipboardPaste, PhoneCall, RotateCcw, Share2, ShieldCheck, TriangleAlert, Volume2, VolumeX } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type RefObject } from "react";
import { Link, useLocation } from "react-router";
import { api, type Campaign, type CheckResult, type LibraryItem } from "../api";
import { KindIcon } from "../categories";
import { CampaignRow } from "../components/CampaignRow";
import { Marked, Reasons } from "../components/Marked";
import { Mitra, Says } from "../components/Mitra";
import { PhoneDemo } from "../components/PhoneDemo";
import { useI18n } from "../i18n";

export function Check() {
  const { t, lang, problem } = useI18n();
  const [text, setText] = useState("");
  const [checked, setChecked] = useState<{ text: string; result: CheckResult } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [library, setLibrary] = useState<LibraryItem[]>([]);
  const [campaigns, setCampaigns] = useState<Campaign[] | null>(null);
  const heading = useRef<HTMLHeadingElement>(null), field = useRef<HTMLTextAreaElement>(null);
  const { key } = useLocation();

  const run = useCallback(async (message: string) => {
    const clean = message.trim();
    if (clean.length < 3) { setError(t("home.empty")); field.current?.focus(); return; }
    setBusy(true); setError("");
    try { setChecked({ text: clean, result: await api<CheckResult>("/check", { method: "POST", body: { text: clean } }) }); } catch (e) { setError(problem(e)); } finally { setBusy(false); }
  }, [t, problem]);

  useEffect(() => { setChecked(null); }, [key]);          // the logo and the "Check" link start again
  useEffect(() => { if (checked) { window.scrollTo(0, 0); heading.current?.focus({ preventScroll: true }); } }, [checked]);
  useEffect(() => {
    api<LibraryItem[]>("/library").then(setLibrary).catch(() => {});
    api<Campaign[]>("/campaigns?limit=5").then(setCampaigns).catch(() => {});
    if (!new URLSearchParams(location.search).has("shared") || !("caches" in window)) return;
    history.replaceState(null, "", "/");
    caches.open("shared").then(async (store) => {
      const shared = await (await store.match("/shared-message"))?.text();
      await store.delete("/shared-message");
      if (shared) { setText(shared); run(shared); }
    });
  }, []);

  if (checked) return <Result {...checked} heading={heading} again={() => { setChecked(null); setText(""); }} />;
  const hour = Number(new Date().toLocaleString("en-GB", { hour: "2-digit", hour12: false, timeZone: "Asia/Kolkata" }));
  const greeting = t(hour >= 4 && hour < 12 ? "greet.morning" : hour >= 16 ? "greet.evening" : "greet.day");
  const help = [["hello", "home.h1", "home.h1d"], ["look", "home.h2", "home.h2d"], ["cheer", "home.h3", "home.h3d"]] as const;
  return (
    <main id="main">
      <section className="hero">
        <div className="wrap">
          <div className="pitch"><Mitra pose={error ? "careful" : busy || text ? "look" : "hello"} early /><p className="greeting">{greeting}</p><h1>{t("home.title")}</h1><p>{t("home.lead")}</p></div>
          <form className="composer" onSubmit={(e) => { e.preventDefault(); run(text); }}>
            <div className="toprow"><label htmlFor="message">{t("home.label")}</label>
              {text ? <button type="button" className="link" onClick={() => { setText(""); field.current?.focus(); }}>{t("home.clear")}</button>
                : navigator.clipboard?.readText! && <button type="button" className="link" onClick={() => navigator.clipboard.readText().then((v) => { setText(v.slice(0, 4000)); field.current?.focus(); }).catch(() => field.current?.focus())}><ClipboardPaste size={17} aria-hidden="true" />{t("home.paste")}</button>}
            </div>
            <textarea id="message" ref={field} value={text} maxLength={4000} rows={4} dir="auto" placeholder={t("home.placeholder")} onChange={(e) => { setText(e.target.value); setError(""); }} onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) run(text); }} />
            {error && <p className="error" role="alert">{error}</p>}
            <div className="bottomrow"><button className="primary" disabled={busy}>{t(busy ? "say.look" : "home.button")}</button><p><ShieldCheck size={18} aria-hidden="true" />{t("home.private")}</p></div>
          </form>
          <PhoneDemo library={library} />
          {library.length > 0 && <div className="tries"><p>{t("home.try")}</p><ul>{library.slice(0, 6).map((item) => <li key={item.id}><button onClick={() => { setText(item.example); run(item.example); }}><KindIcon id={item.id} size={18} />{item.name[lang]}</button></li>)}</ul></div>}
        </div>
      </section>

      <section className="wrap band"><h2>{t("home.together")}</h2>
        <ol className="helps">{help.map(([pose, title, words]) => <li key={pose} className={pose}><Mitra pose={pose} /><div><h3>{t(title)}</h3><p>{t(words)}</p></div></li>)}</ol></section>

      {campaigns && <section className="tinted"><div className="wrap band"><div className="sectionhead"><div><h2>{t("home.now")}</h2><p>{t("home.nowLead")}</p></div><Link className="more" to="/live">{t("home.all")}<ArrowRight size={18} aria-hidden="true" /></Link></div>
        {campaigns.length ? <ul className="campaigns">{campaigns.map((c) => <CampaignRow key={c.id} item={c} />)}</ul> : <Says pose="calm">{t("live.empty")}</Says>}</div></section>}

      <section className="wrap band"><div className="invite"><Mitra pose="careful" /><div><h2>{t("home.practice")}</h2><p>{t("home.practiceLead")}</p><Link className="button primary" to="/practice">{t("home.practiceButton")}</Link></div></div></section>
    </main>
  );
}

function Result({ text, result, heading, again }: { text: string; result: CheckResult; heading: RefObject<HTMLHeadingElement | null>; again: () => void }) {
  const { t, lang } = useI18n();
  const [active, setActive] = useState<number | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [note, setNote] = useState("");
  const shown = result.reasons.filter((r) => r.id !== "model" || result.reasons.length === 1);
  const summary = [t(`verdict.${result.verdict}`), t(`say.${result.verdict}`), result.category_name?.[lang], ...(result.verdict === "low" ? [] : shown.slice(0, 3).map((r) => r.title[lang])), result.caution?.[lang], ...result.advice[lang]].filter(Boolean) as string[];

  useEffect(() => () => window.speechSynthesis?.cancel(), []);
  const speak = () => {
    speechSynthesis.cancel();
    if (speaking) return setSpeaking(false);
    const words = new SpeechSynthesisUtterance(summary.join(". "));
    words.lang = `${lang}-IN`; words.rate = 0.9; words.onend = words.onerror = () => setSpeaking(false);
    speechSynthesis.speak(words); setSpeaking(true);
  };
  const share = async () => {
    const body = `ScamTrace: ${summary.join("\n")}\n\n"${text.slice(0, 300)}"\n\n${location.origin}`;
    if (navigator.share) return navigator.share({ text: body }).catch(() => {});
    try { await navigator.clipboard.writeText(body); setNote(t("result.copied")); } catch { setNote(body); }
  };
  return (
    <main id="main" className={`wrap band result ${result.verdict}`}>
      <section>
        <Says big pose={result.verdict === "high" ? "stop" : result.verdict === "suspicious" ? "careful" : "calm"} size={210}><h1 ref={heading} tabIndex={-1}>{t(`verdict.${result.verdict}`)}</h1><p>{t(`say.${result.verdict}`)}</p></Says>
        {result.category_name && result.category && <p className="kind"><KindIcon id={result.category} />{result.category_name[lang]}</p>}
        <Meter score={result.score} />
        <div className="paper"><Marked text={text} reasons={shown} active={active} onPick={setActive} /></div>
        {result.verdict !== "low" && <Already />}
        {result.caution && <p className="notice"><TriangleAlert size={22} aria-hidden="true" />{result.caution[lang]}</p>}
        {result.limited_language && <p className="notice"><TriangleAlert size={22} aria-hidden="true" />{t("result.limited")}</p>}
        {result.campaign_id && <p><Link className="more" to={`/campaigns/${result.campaign_id}`}>{t("result.matches")}<ArrowRight size={18} aria-hidden="true" /></Link></p>}
        <div className="actions">
          <button className="primary" onClick={again}><RotateCcw size={18} aria-hidden="true" />{t("result.again")}</button>
          {"speechSynthesis" in window && <button onClick={speak}>{speaking ? <VolumeX size={19} aria-hidden="true" /> : <Volume2 size={19} aria-hidden="true" />}{t(speaking ? "result.stop" : "result.listen")}</button>}
          <button onClick={share}><Share2 size={18} aria-hidden="true" />{t("result.share")}</button>
        </div>
        <p role="status" className="quiet">{note}</p>
      </section>
      <aside>
        <div className="todo"><h2>{t("result.todo")}</h2><ol>{result.advice[lang].map((line) => <li key={line}>{line}</li>)}</ol></div>
        {shown.length > 0 && <div><h2>{t("result.found")}</h2><Reasons reasons={shown} active={active} onPick={setActive} /></div>}
      </aside>
      <div className="after"><Report text={text} open={result.verdict !== "low"} /><Feedback text={text} /></div>
    </main>
  );
}

/** The question a friend would ask next. */
function Already() {
  const { t } = useI18n();
  const [answer, setAnswer] = useState<boolean | null>(null);
  return (
    <div className="already">
      <p><strong>{t("after.ask")}</strong></p>
      <div className="actions"><button aria-pressed={answer === true} onClick={() => setAnswer(true)}>{t("result.yes")}</button><button aria-pressed={answer === false} onClick={() => setAnswer(false)}>{t("result.no")}</button></div>
      <div role="status">{answer === false && <p>{t("after.good")}</p>}
        {answer && <><p>{t("after.now")}</p><ol><li>{t("after.a1")}</li><li>{t("after.a2")}</li><li>{t("after.a3")}</li></ol><a className="button urgent" href="tel:1930"><PhoneCall size={19} aria-hidden="true" />{t("after.a1")}</a></>}</div>
    </div>
  );
}

function Meter({ score }: { score: number }) {
  const { t } = useI18n();
  return (
    <div className="meter" role="img" aria-label={`${t("result.risk")}: ${score} / 100`}>
      <span>{t("result.risk")}</span><span className="rail"><i /><i /><i /><b style={{ left: `${score}%` }} /></span><strong>{score}<small>/100</small></strong>
    </div>
  );
}

function Report({ text, open }: { text: string; open: boolean }) {
  const { t, problem } = useI18n();
  const [states, setStates] = useState<string[]>([]);
  const [state, setState] = useState("");
  const [status, setStatus] = useState<"idle" | "busy" | "done">("idle");
  const [error, setError] = useState("");
  useEffect(() => { api<string[]>("/states").then(setStates).catch(() => {}); }, []);
  if (status === "done") return <p className="done" role="status">{t("report.done")}</p>;
  return (
    <details open={open}>
      <summary>{t("report.title")}</summary>
      <p>{t("report.lead")}</p>
      <form className="inline" onSubmit={async (e) => {
        e.preventDefault(); setStatus("busy"); setError("");
        try { await api("/reports", { method: "POST", body: { text, state: state || null } }); setStatus("done"); } catch (err) { setError(problem(err)); setStatus("idle"); }
      }}>
        <label>{t("report.state")}<select value={state} onChange={(e) => setState(e.target.value)}><option value="">{t("report.noState")}</option>{states.map((s) => <option key={s}>{s}</option>)}</select></label>
        <button disabled={status === "busy"}>{t("report.button")}</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </details>
  );
}

function Feedback({ text }: { text: string }) {
  const { t } = useI18n();
  const [step, setStep] = useState<"ask" | "consent" | "done">("ask");
  const send = (correct: boolean, share: boolean) => { setStep("done"); api("/feedback", { method: "POST", body: { text, correct, share_text: share } }).catch(() => {}); };
  if (step === "done") return <p className="feedback" role="status">{t("result.thanks")}</p>;
  if (step === "consent") return <div className="feedback"><span>{t("result.consent")}</span><button onClick={() => send(false, true)}>{t("result.keep")}</button><button onClick={() => send(false, false)}>{t("result.dontKeep")}</button></div>;
  return <div className="feedback"><span>{t("result.right")}</span><button onClick={() => send(true, false)}>{t("result.yes")}</button><button onClick={() => setStep("consent")}>{t("result.no")}</button></div>;
}
