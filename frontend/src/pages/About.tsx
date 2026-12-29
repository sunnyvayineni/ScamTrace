import { useEffect, useState } from "react";
import { api, type Status } from "../api";
import { Mitra } from "../components/Mitra";
import { useI18n } from "../i18n";
import type { Key } from "../locales/en";
import { maker, measured } from "../site";

export function About() {
  const { t } = useI18n();
  const [status, setStatus] = useState<Status | null>(null);
  useEffect(() => { api<Status>("/status").then(setStatus).catch(() => {}); }, []);
  const steps: [Key, Key][] = [["about.s1", "about.s1d"], ["about.s2", "about.s2d"], ["about.s3", "about.s3d"], ["about.s4", "about.s4d"]];
  return (
    <main id="main" className="about">
      <section className="hero plain"><div className="wrap"><div className="pitch"><h1>{t("about.title")}</h1><p>{t("about.lead")}</p></div><div className="stage solo"><span className="sun" aria-hidden="true" /><Mitra pose="hello" early /></div></div></section>
      <section className="wrap band"><div className="why"><h2>{t("about.me")}</h2><p className="lead">{t("about.meText")}</p></div><h2>{t("about.how")}</h2><ol className="steps">{steps.map(([title, text]) => <li key={title}><h3>{t(title)}</h3><p>{t(text)}</p></li>)}</ol></section>
      <section className="tinted"><div className="wrap band"><h2>{t("about.accuracy")}</h2><p className="lead">{t("about.accuracyLead")}</p>
        <div className="tests">
          <Dots title={t("about.scams")} parts={[["yes", t("about.flagged"), measured.flagged], ["half", t("about.cautioned"), measured.cautioned], ["no", t("about.missed"), measured.missed]]} />
          <Dots title={t("about.genuine")} parts={[["yes", t("about.cleared"), measured.cleared], ["no", t("about.falseAlarm"), measured.falseAlarm]]} />
        </div></div></section>
      <section className="wrap band pair">
        <div><h2>{t("about.privacy")}</h2><ul>{(["about.p1", "about.p2", "about.p3", "about.p4"] as Key[]).map((k) => <li key={k}>{t(k)}</li>)}</ul></div>
        <div><h2>{t("about.limits")}</h2><ul>{(["about.l1", "about.l2", "about.l3"] as Key[]).map((k) => <li key={k}>{t(k)}</li>)}</ul></div>
        {status && <div><h2>{t("about.status")}</h2><p className="statusline"><i className={status.working ? "pulse on" : "pulse bad"} /><strong>{t(status.working ? "about.working" : "about.problem")}</strong></p>
          <table><tbody>{(["database", "queue"] as const).map((p) => <tr key={p}><td>{t(`about.${p}`)}</td><td>{status.parts[p].working ? `${status.parts[p].ms} ms` : "–"}</td></tr>)}<tr><td>ScamTrace</td><td>{status.version}</td></tr></tbody></table></div>}
        {maker.name && <div><h2>{t("about.maker")}</h2><p><strong>{maker.name}</strong>{maker.role && <><br />{maker.role}</>}</p><p className="facts">{maker.github && <a href={maker.github}>GitHub</a>}{maker.linkedin && <a href={maker.linkedin}>LinkedIn</a>}</p></div>}
      </section>
    </main>
  );
}

function Dots({ title, parts }: { title: string; parts: ["yes" | "half" | "no", string, number][] }) {
  return (
    <figure className="dotchart"><figcaption>{title}</figcaption>
      <div aria-hidden="true">{parts.flatMap(([kind, , n]) => Array.from({ length: n }, (_, i) => <i key={kind + i} className={kind} />))}</div>
      <ul>{parts.map(([kind, label, n]) => <li key={kind}><i className={kind} aria-hidden="true" /><strong>{n}</strong> {label}</li>)}</ul>
    </figure>
  );
}
