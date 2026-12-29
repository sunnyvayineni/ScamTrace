import { Download, Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, type Campaign, type LiveEvent, type Statistics } from "../api";
import { KindIcon } from "../categories";
import { CampaignRow } from "../components/CampaignRow";
import { Hours, StateMap, Trend, TypeBars } from "../components/Charts";
import { Says } from "../components/Mitra";
import { useI18n } from "../i18n";

export function Live() {
  const { t, lang, number, clock, problem } = useI18n();
  const [stats, setStats] = useState<Statistics | null>(null);
  const [names, setNames] = useState<Statistics["categories"]>([]);
  const [states, setStates] = useState<string[]>([]);
  const [items, setItems] = useState<Campaign[]>([]);
  const [days, setDays] = useState(30);
  const [category, setCategory] = useState("");
  const [state, setState] = useState("");
  const [words, setWords] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("recent");
  const [error, setError] = useState("");
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const [tick, setTick] = useState(0);

  useEffect(() => { api<string[]>("/states").then(setStates).catch(() => {}); }, []);
  useEffect(() => { const wait = setTimeout(() => setQuery(words), 300); return () => clearTimeout(wait); }, [words]);
  useEffect(() => {
    let stale = false;
    const filter = `${category && `&category=${category}`}${state && `&state=${encodeURIComponent(state)}`}`;
    api<Statistics>(`/statistics?days=${days}${filter}`).then((s) => { if (stale) return; setStats(s); setError(""); setNames((old) => [...s.categories, ...old.filter((o) => !s.categories.some((c) => c.id === o.id))]); }).catch((e) => !stale && setError(problem(e)));
    return () => { stale = true; };
  }, [days, category, state, tick, problem]);
  useEffect(() => {
    let stale = false;
    const filter = new URLSearchParams({ limit: "50", sort, ...(category && { category }), ...(state && { state }), ...(query && { q: query }) });
    api<Campaign[]>(`/campaigns?${filter}`).then((c) => { if (!stale) setItems(c); }).catch(() => {});
    return () => { stale = true; };
  }, [category, state, query, sort, tick]);

  // New reports arrive over a WebSocket. If it drops we try again, waiting a little longer each time.
  const refresh = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => {
    let socket: WebSocket, retry: ReturnType<typeof setTimeout>, wait = 1000, closed = false;
    const connect = () => {
      socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/live`);
      socket.onopen = () => { setConnected(true); wait = 1000; };
      socket.onmessage = (m) => {
        const event = JSON.parse(m.data) as LiveEvent;
        if (event.type === "report") setEvents((old) => [event, ...old].slice(0, 5));
        clearTimeout(refresh.current); refresh.current = setTimeout(() => setTick((n) => n + 1), 500);   // many reports at once cause one refresh
      };
      socket.onclose = () => { setConnected(false); if (!closed) { retry = setTimeout(connect, wait); wait = Math.min(wait * 2, 30000); } };
    };
    connect();
    return () => { closed = true; clearTimeout(retry); clearTimeout(refresh.current); socket.close(); };
  }, []);

  if (!stats) return <main id="main" className="wrap band"><h1>{t("live.title")}</h1>{error && <><p className="error">{error}</p><button onClick={() => setTick(tick + 1)}>{t("error.retry")}</button></>}</main>;
  const nameOf = (id: string) => names.find((c) => c.id === id)?.name[lang] ?? "";
  const change = stats.previous_reports ? Math.round((100 * (stats.reports - stats.previous_reports)) / stats.previous_reports) : null;
  const checked = stats.checks.high + stats.checks.suspicious + stats.checks.low;
  const filtered = category || state;
  return (
    <main id="main" className="wrap band dashboard">
      <div className="pagehead"><h1>{t("live.title")}</h1>
        <p className="lead">{t("live.summary", { n: number(stats.reports), days })} {!category && stats.categories[0] && t("live.top", { name: stats.categories[0].name[lang] })}</p></div>

      <div className="ticker"><p role="status"><i className={connected ? "pulse on" : "pulse"} />{events[0] ? <strong>{t("live.new", { name: nameOf(events[0].category) })}{events[0].state && `, ${events[0].state}`}</strong> : t(connected ? "live.waiting" : "live.reconnecting")}</p>
        <time>{t("live.updated", { time: clock(stats.updated_at) })}</time></div>
      {stats.includes_demo && <p className="demo">{t("live.demo")}</p>}

      <div className="filters">
        <div className="segments" role="group" aria-label={t("live.period")}>{[7, 30, 90].map((n) => <button key={n} aria-pressed={days === n} onClick={() => setDays(n)}>{t("live.days", { n })}</button>)}</div>
        <label>{t("live.type")}<select value={category} onChange={(e) => setCategory(e.target.value)}><option value="">{t("live.all")}</option>{names.map((c) => <option key={c.id} value={c.id}>{c.name[lang]}</option>)}</select></label>
        <label>{t("live.state")}<select value={state} onChange={(e) => setState(e.target.value)}><option value="">{t("live.all")}</option>{states.map((s) => <option key={s}>{s}</option>)}</select></label>
        {filtered && <button className="link" onClick={() => { setCategory(""); setState(""); }}>{t("live.clear")}</button>}
      </div>
      {error && <p className="error" role="alert">{error}</p>}

      <dl className="figures">
        <div><dt>{t("live.reports")}</dt><dd>{number(stats.reports)}</dd><p>{change === null ? t("live.newData") : change === 0 ? t("live.same", { days }) : t(change > 0 ? "live.up" : "live.down", { n: Math.abs(change), days })}</p></div>
        <div><dt>{t("live.campaigns")}</dt><dd>{number(stats.campaigns)}</dd></div>
        <div><dt>{t("live.states")}</dt><dd>{stats.states.length}<small> / 36</small></dd></div>
        <div><dt>{t("live.checked")}</dt><dd>{number(checked)}</dd>{checked > 0 && <p>{t("live.warned", { n: Math.round((100 * (checked - stats.checks.low)) / checked) })}</p>}</div>
      </dl>
      <div className="charts">
        <Trend title={t("live.perDay")} data={stats.daily} before={stats.previous_daily} />
        <TypeBars title={t("live.byType")} rows={stats.categories} chosen={category} onPick={setCategory} />
        <StateMap rows={stats.states} chosen={state} onPick={setState} />
        <Hours data={stats.hours} />
        {events.length > 0 && <figure className="chart"><figcaption><h3>{t("live.waiting")}</h3></figcaption><ul className="events">{events.map((e, i) => <li key={e.at + i}><KindIcon id={e.category} size={18} /><span>{nameOf(e.category)}{e.state && `, ${e.state}`}</span><time>{clock(e.at)}</time></li>)}</ul></figure>}
      </div>

      <div className="sectionhead"><h2>{t("live.list")}</h2>
        <div className="filters"><label className="search"><Search size={18} aria-hidden="true" /><input type="search" value={words} placeholder={t("live.search")} aria-label={t("live.search")} onChange={(e) => setWords(e.target.value)} /></label>
          <label>{t("live.sort")}<select value={sort} onChange={(e) => setSort(e.target.value)}><option value="recent">{t("live.recent")}</option><option value="largest">{t("live.largest")}</option></select></label></div></div>
      {items.length ? <ul className="campaigns">{items.map((c) => <CampaignRow key={c.id} item={c} fresh={events[0]?.campaign_id === c.id} />)}</ul> : <Says pose="calm">{t(filtered || query ? "live.none" : "live.empty")}</Says>}
      <p><a className="more" href="/api/v1/statistics/export.csv"><Download size={18} aria-hidden="true" />{t("live.download")}</a></p>
    </main>
  );
}
