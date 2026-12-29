import { Check as Tick, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type PracticeItem } from "../api";
import { Marked, Reasons } from "../components/Marked";
import { Says, useReady } from "../components/Mitra";
import { useI18n } from "../i18n";

export function Practice() {
  const { t, problem } = useI18n();
  const [items, setItems] = useState<PracticeItem[]>([]);
  const [answers, setAnswers] = useState<boolean[]>([]);
  const [at, setAt] = useState(0);
  const [error, setError] = useState("");
  useReady("look", "cheer", "careful");
  const outcome = useRef<HTMLHeadingElement>(null);
  const start = useCallback(() => { api<PracticeItem[]>("/practice").then((m) => { setItems(m); setAnswers([]); setAt(0); setError(""); }).catch((e) => setError(problem(e))); }, [problem]);
  useEffect(() => { start(); }, []);
  useEffect(() => { if (answers.length > at) outcome.current?.focus(); }, [answers, at]);

  if (!items.length) return <main id="main" className="wrap band narrow"><h1>{t("practice.title")}</h1>{error && <><p className="error">{error}</p><button onClick={start}>{t("error.retry")}</button></>}</main>;
  const dots = <ol className="dots" aria-hidden="true">{items.map((m, i) => <li key={i} className={i < answers.length ? (answers[i] === m.is_scam ? "good" : "bad") : i === at ? "here" : ""}>{i < answers.length && (answers[i] === m.is_scam ? <Tick size={16} /> : <X size={16} />)}</li>)}</ol>;
  if (at >= items.length) {
    const right = answers.filter((a, i) => a === items[i].is_scam).length, missed = items.filter((m, i) => m.is_scam && !answers[i]).length;
    return <main id="main" className="wrap band narrow"><h1>{t("practice.score", { n: right, total: items.length })}</h1>{dots}<Says pose={missed ? "careful" : "cheer"} size={200}><p>{missed ? t("practice.missed", { n: missed }) : t("practice.allCaught")}</p></Says><button className="primary" onClick={start}>{t("practice.again")}</button></main>;
  }
  const item = items[at], answered = answers.length > at, correct = answers[at] === item.is_scam;
  return (
    <main id="main" className="wrap band narrow">
      <h1>{t("practice.title")}</h1>
      <p className="lead">{t("practice.count", { n: at + 1, total: items.length })}. {t("practice.made")}</p>
      {dots}
      <Says pose={answered ? (correct ? "cheer" : "careful") : "look"} size={130}><p role="status">{t(answered ? (correct ? "practice.sayRight" : "practice.sayWrong") : "practice.sayStart")}</p></Says>
      <div className="phone"><p className="sender">{item.sender}</p><div className="bubble"><Marked text={item.text} reasons={answered ? item.reasons : []} /></div></div>
      {answered ? <div>
        <h2 ref={outcome} tabIndex={-1} className={correct ? "right" : "wrong"}>{t(correct ? "practice.right" : "practice.wrong")} {t(item.is_scam ? "practice.isScam" : "practice.isGenuine")}</h2>
        {item.is_scam ? <Reasons reasons={item.reasons} few={3} /> : <p>{t("practice.whyGenuine")}</p>}
        <p><button className="primary" onClick={() => setAt(at + 1)}>{t(at + 1 === items.length ? "practice.see" : "practice.next")}</button></p>
      </div> : <div className="choice"><button onClick={() => setAnswers([...answers, false])}>{t("practice.genuine")}</button><button onClick={() => setAnswers([...answers, true])}>{t("practice.scam")}</button></div>}
    </main>
  );
}
