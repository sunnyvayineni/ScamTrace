import { Link } from "react-router";
import { useI18n } from "../i18n";
import { maker } from "../site";
import { Logo } from "./Logo";

export function Footer() {
  const { t } = useI18n();
  return (
    <footer className="foot">
      <div className="wrap">
        <div className="footnote"><Logo /><p>{t("foot.note")}</p>{maker.name && <p>{maker.github ? <a href={maker.github}>{maker.name}</a> : maker.name}</p>}</div>
        <div><h2>{t("foot.product")}</h2><Link to="/">{t("nav.check")}</Link><Link to="/live">{t("nav.live")}</Link><Link to="/learn">{t("nav.learn")}</Link><Link to="/practice">{t("nav.practice")}</Link></div>
        <div><h2>{t("foot.more")}</h2><Link to="/about">{t("nav.about")}</Link><Link to="/developers">{t("nav.developers")}</Link><Link to="/account">{t("nav.account")}</Link></div>
        <div><h2>{t("foot.help")}</h2><a href="tel:1930">{t("foot.helpline")}</a><a href="https://cybercrime.gov.in" rel="noreferrer">{t("foot.portal")}</a></div>
      </div>
    </footer>
  );
}
