import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router";
import type { Campaign } from "../api";
import { KindIcon } from "../categories";
import { useI18n } from "../i18n";
import { Spark } from "./Charts";

export function CampaignRow({ item, fresh }: { item: Campaign; fresh?: boolean }) {
  const { lang, t, ago, full, number } = useI18n();
  return (
    <li className={fresh ? "campaign fresh" : "campaign"}>
      <KindIcon id={item.category} />
      <div className="what"><Link to={`/campaigns/${item.id}`}>{item.category_name[lang]}</Link><p dir="auto">{item.sample_text}</p></div>
      <Spark data={item.spark} />
      <div className="count"><span>{t("live.people", { n: number(item.reporter_count) })}</span><time dateTime={item.last_seen} title={full(item.last_seen)}>{ago(item.last_seen)}</time>{item.rising && <em><ArrowUpRight size={16} aria-hidden="true" />{t("live.rising")}</em>}</div>
    </li>
  );
}
