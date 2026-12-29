import { useEffect, useState } from "react";
import { NavLink, useParams } from "react-router";
import { api, type LibraryItem } from "../api";
import { KindIcon } from "../categories";
import { Marked, Reasons } from "../components/Marked";
import { Mitra } from "../components/Mitra";
import { useI18n } from "../i18n";

export function Learn() {
  const { t, lang, problem } = useI18n();
  const { id } = useParams();
  const [items, setItems] = useState<LibraryItem[]>([]);
  const [error, setError] = useState("");
  const [active, setActive] = useState<number | null>(null);
  useEffect(() => { api<LibraryItem[]>("/library").then(setItems).catch((e) => setError(problem(e))); }, [problem]);
  const item = items.find((i) => i.id === id) ?? items[0];
  return (
    <main id="main" className="wrap band">
      <div className="pagehead withfriend"><div><h1>{t("learn.title")}</h1><p className="lead">{t("learn.lead")}</p></div><Mitra pose="look" size={190} /></div>
      {error && <p className="error">{error}</p>}
      {item && <div className="library">
        <nav aria-label={t("live.type")}>{items.map((i) => <NavLink key={i.id} to={`/learn/${i.id}`} className={i === item ? "active" : ""} aria-current={i === item ? "page" : undefined}><KindIcon id={i.id} size={20} />{i.name[lang]}</NavLink>)}</nav>
        <article key={item.id}>
          <h2>{item.name[lang]}</h2>
          <h3>{t("learn.example")}</h3>
          <div className="paper"><Marked text={item.example} reasons={item.reasons} active={active} onPick={setActive} /></div>
          <div className="todo"><h3>{t("learn.safe")}</h3><p>{t(`safe.${item.id}` as "safe.bank")}</p></div>
          <h3>{t("campaign.spot")}</h3>
          <Reasons reasons={item.reasons} active={active} onPick={setActive} />
        </article>
      </div>}
    </main>
  );
}
