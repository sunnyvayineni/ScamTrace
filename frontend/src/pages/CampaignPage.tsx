import { ArrowLeft, BadgeCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { api, type CampaignDetail } from "../api";
import { KindIcon } from "../categories";
import { SimpleBars, Trend } from "../components/Charts";
import { Marked, Reasons } from "../components/Marked";
import { useI18n } from "../i18n";

export function CampaignPage() {
  const { id } = useParams();
  const { t, lang, number, ago, full } = useI18n();
  const [item, setItem] = useState<CampaignDetail | null>(null);
  const [missing, setMissing] = useState(false);
  const [active, setActive] = useState<number | null>(null);
  useEffect(() => { api<CampaignDetail>(`/campaigns/${id}`).then(setItem).catch(() => setMissing(true)); }, [id]);
  const back = <p><Link className="more" to="/live"><ArrowLeft size={18} aria-hidden="true" />{t("live.title")}</Link></p>;
  if (missing) return <main id="main" className="wrap band">{back}<h1>{t("campaign.missing")}</h1></main>;
  if (!item) return <main id="main" className="wrap band">{back}</main>;
  return (
    <main id="main" className="wrap band split">
      <section>
        {back}
        <h1 className="withicon"><KindIcon id={item.category} size={30} />{item.category_name[lang]}</h1>
        <p className="lead">{t("live.people", { n: number(item.reporter_count) })}</p>
        <p className="facts"><span title={full(item.first_seen)}>{t("campaign.first", { time: ago(item.first_seen) })}</span><span title={full(item.last_seen)}>{t("campaign.last", { time: ago(item.last_seen) })}</span>{item.rising && <strong>{t("live.rising")}</strong>}{item.confirmed && <span><BadgeCheck size={18} aria-hidden="true" />{t("campaign.confirmed")}</span>}</p>
        {item.is_demo && <p className="demo">{t("live.demo")}</p>}
        <div className="paper"><Marked text={item.sample_text} reasons={item.reasons} active={active} onPick={setActive} /></div>
        <Trend title={t("live.perDay")} data={item.daily} />
        <div className="dare small"><p>{t("campaign.got")}</p><Link className="button primary" to="/">{t("nav.check")}</Link></div>
      </section>
      <aside>
        <div><h2>{t("campaign.spot")}</h2><Reasons reasons={item.reasons} active={active} onPick={setActive} /></div>
        {t(`safe.${item.category}` as "safe.bank") && <div className="todo"><h2>{t("learn.safe")}</h2><p>{t(`safe.${item.category}` as "safe.bank")}</p></div>}
        {item.websites.length > 0 && <div><h2>{t("campaign.sites")}</h2><ul className="sites">{item.websites.map((w) => <li key={w}>{w}</li>)}</ul></div>}
        {item.states.length > 0 && <SimpleBars title={t("live.byState")} rows={item.states} />}
      </aside>
    </main>
  );
}
