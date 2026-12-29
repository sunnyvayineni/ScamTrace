import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { Statistics } from "../api";
import { KindIcon } from "../categories";
import { useI18n } from "../i18n";

function useWidth(start: number) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(start);
  useEffect(() => {
    const watch = new ResizeObserver(([entry]) => setWidth(Math.max(240, Math.round(entry.contentRect.width))));
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, []);
  return [box, width] as const;
}

/** Round axis top, so the middle line is a whole number too. */
export function niceTop(max: number): number {
  if (max <= 4) return 4;
  const step = 10 ** Math.floor(Math.log10(max));
  return [1, 2, 4, 6, 8, 10].map((n) => n * step).find((n) => n >= max && n % 2 === 0) ?? 10 * step;
}

function Frame({ title, note, table, children }: { title: string; note?: string; table?: ReactNode; children: ReactNode }) {
  const { t } = useI18n();
  const [asTable, setAsTable] = useState(false);
  const id = useId();
  return (
    <figure className="chart" aria-labelledby={id}>
      <figcaption><div><h3 id={id}>{title}</h3>{note && <p>{note}</p>}</div>{table && <button className="link" onClick={() => setAsTable(!asTable)}>{t(asTable ? "live.chart" : "live.table")}</button>}</figcaption>
      {asTable ? <div className="scroll">{table}</div> : children}
    </figure>
  );
}

export function Trend({ data, before, title }: { data: [string, number][]; before?: number[]; title: string }) {
  const { t, day, number } = useI18n();
  const [box, W] = useWidth(720);
  const [at, setAt] = useState<number | null>(null);
  const H = 240, left = 36, right = 10, top = 14, bottom = 28, last = data.length - 1;
  const peak = niceTop(Math.max(...data.map((d) => d[1]), ...(before ?? [])));
  const x = (i: number) => left + (i / last) * (W - left - right), y = (v: number) => top + (1 - v / peak) * (H - top - bottom);
  const line = (values: number[]) => values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  const now = line(data.map((d) => d[1]));
  const pick = (e: React.PointerEvent<SVGSVGElement>) => setAt(Math.max(0, Math.min(last, Math.round(((e.clientX - e.currentTarget.getBoundingClientRect().left - left) / (W - left - right)) * last))));
  const count = W < 480 ? 3 : 5, ticks = Array.from({ length: count }, (_, i) => Math.round((i * last) / (count - 1)));
  return (
    <Frame title={title} table={<table><thead><tr><th>{t("live.day")}</th><th>{t("live.this")}</th>{before && <th>{t("live.before")}</th>}</tr></thead><tbody>{data.map(([d, n], i) => <tr key={d}><td>{day(d)}</td><td>{n}</td>{before && <td>{before[i]}</td>}</tr>).reverse()}</tbody></table>}>
      {before && <p className="legend"><span><i className="now" />{t("live.this")}</span><span><i className="then" />{t("live.before")}</span></p>}
      <div ref={box} className="plot">
        <svg width={W} height={H} role="img" tabIndex={0} aria-label={`${title}: ${number(data.reduce((s, d) => s + d[1], 0))}`} onPointerMove={pick} onPointerDown={pick} onPointerLeave={() => setAt(null)} onBlur={() => setAt(null)}
          onKeyDown={(e) => { const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (step) { e.preventDefault(); setAt(Math.max(0, Math.min(last, (at ?? last) + step))); } }}>
          {[0, peak / 2, peak].map((v) => <g key={v}><line x1={left} x2={W - right} y1={y(v)} y2={y(v)} className="grid" /><text x={left - 8} y={y(v) + 4} textAnchor="end">{number(v)}</text></g>)}
          {ticks.map((i) => <text key={i} x={x(i)} y={H - 6} textAnchor={i === 0 ? "start" : i === last ? "end" : "middle"}>{day(data[i][0])}</text>)}
          <path d={`${now}L${x(last)} ${y(0)}L${x(0)} ${y(0)}Z`} className="wash" />
          {before && <path d={line(before)} className="line then" />}
          <path d={now} className="line" />
          {at !== null && <line x1={x(at)} x2={x(at)} y1={top} y2={y(0)} className="cross" />}
          {at !== null && before && <circle cx={x(at)} cy={y(before[at])} r={4} className="dot then" />}
          <circle cx={x(at ?? last)} cy={y(data[at ?? last][1])} r={5} className="dot" />
        </svg>
        {at !== null && <div className="tip" style={at > last / 2 ? { right: W - x(at) + 12 } : { left: x(at) + 12 }}><strong>{day(data[at][0])}</strong><span>{t("live.this")}: {data[at][1]}</span>{before && <span>{t("live.before")}: {before[at]}</span>}</div>}
      </div>
    </Frame>
  );
}

export function Spark({ data }: { data: number[] }) {
  if (data.length < 2) return <span className="spark" />;
  const top = Math.max(...data, 1), W = 110, H = 32;
  const points = data.map((v, i) => `${(2 + (i / (data.length - 1)) * (W - 8)).toFixed(1)},${(H - 4 - (v / top) * (H - 9)).toFixed(1)}`);
  const [ex, ey] = points.at(-1)!.split(",");
  return <svg className="spark" width={W} height={H} aria-hidden="true"><polyline points={points.join(" ")} /><circle cx={ex} cy={ey} r="3" /></svg>;
}

export function TypeBars({ rows, chosen, onPick, title }: { rows: Statistics["categories"]; chosen: string; onPick: (id: string) => void; title: string }) {
  const { lang, number, t } = useI18n();
  const most = Math.max(...rows.map((r) => r.reports), 1);
  return (
    <Frame title={title}>
      <ul className="bars">{rows.map((r) => (
        <li key={r.id}><button aria-pressed={chosen === r.id} className={chosen && chosen !== r.id ? "faded" : undefined} onClick={() => onPick(chosen === r.id ? "" : r.id)} title={`${t("live.before")}: ${r.previous}`}>
          <KindIcon id={r.id} size={18} /><span className="name">{r.name[lang]}</span><b>{number(r.reports)}</b><span className="track"><i style={{ width: `${(100 * r.reports) / most}%` }} /></span>
        </button></li>))}</ul>
    </Frame>
  );
}

export function SimpleBars({ rows, title }: { rows: [string, number][]; title: string }) {
  const most = Math.max(...rows.map((r) => r[1]), 1);
  return <Frame title={title}><ul className="bars plain">{rows.map(([name, n]) => <li key={name}><span className="name">{name}</span><b>{n}</b><span className="track"><i style={{ width: `${(100 * n) / most}%` }} /></span></li>)}</ul></Frame>;
}

/** One equal tile per state and union territory, placed roughly where it lies. Small states stay visible. */
const TILES: [string, string, number, number][] = [
  ["Jammu and Kashmir", "JK", 2, 0], ["Ladakh", "LA", 3, 0], ["Punjab", "PB", 2, 1], ["Himachal Pradesh", "HP", 3, 1], ["Chandigarh", "CH", 1, 2], ["Haryana", "HR", 2, 2], ["Delhi", "DL", 3, 2], ["Uttarakhand", "UK", 4, 2],
  ["Sikkim", "SK", 6, 2], ["Arunachal Pradesh", "AR", 8, 2], ["Rajasthan", "RJ", 2, 3], ["Uttar Pradesh", "UP", 3, 3], ["Bihar", "BR", 4, 3], ["Meghalaya", "ML", 6, 3], ["Assam", "AS", 7, 3], ["Nagaland", "NL", 8, 3],
  ["Gujarat", "GJ", 1, 4], ["Madhya Pradesh", "MP", 2, 4], ["Chhattisgarh", "CG", 3, 4], ["Jharkhand", "JH", 4, 4], ["West Bengal", "WB", 5, 4], ["Tripura", "TR", 6, 4], ["Mizoram", "MZ", 7, 4], ["Manipur", "MN", 8, 4],
  ["Dadra and Nagar Haveli and Daman and Diu", "DD", 1, 5], ["Maharashtra", "MH", 2, 5], ["Telangana", "TG", 3, 5], ["Odisha", "OD", 4, 5], ["Goa", "GA", 1, 6], ["Karnataka", "KA", 2, 6], ["Andhra Pradesh", "AP", 3, 6],
  ["Lakshadweep", "LD", 0, 7], ["Kerala", "KL", 2, 7], ["Tamil Nadu", "TN", 3, 7], ["Puducherry", "PY", 4, 7], ["Andaman and Nicobar Islands", "AN", 7, 7],
];
const shade = (n: number, most: number) => (n === 0 ? 0 : Math.min(5, Math.ceil((5 * n) / most)));

function Scale({ most }: { most: number }) {
  const { t } = useI18n();
  return <p className="scale">{t("live.fewer")}{[0, 1, 2, 3, 4, 5].map((s) => <i key={s} className={`s${s}`} />)}{t("live.more")} ({most})</p>;
}

export function StateMap({ rows, chosen, onPick }: { rows: Statistics["states"]; chosen: string; onPick: (state: string) => void }) {
  const { t, number } = useI18n();
  const [over, setOver] = useState<string | null>(null);
  const counts = new Map(rows.map((r) => [r.name, r.reports])), most = Math.max(...counts.values(), 1);
  const shown = over ?? (chosen || rows[0]?.name);
  return (
    <Frame title={t("live.byState")} note={t("live.mapNote")} table={<table><thead><tr><th>{t("live.state")}</th><th>{t("live.reports")}</th></tr></thead><tbody>{rows.map((r) => <tr key={r.name}><td>{r.name}</td><td>{r.reports}</td></tr>)}</tbody></table>}>
      <p className="readout" aria-live="polite">{shown && <><strong>{shown}</strong> {t(counts.get(shown) === 1 ? "live.report1" : "live.reportN", { n: number(counts.get(shown) ?? 0) })}</>}</p>
      <div className="tiles" onPointerLeave={() => setOver(null)}>
        {TILES.map(([name, code, col, row]) => { const n = counts.get(name) ?? 0; return (
          <button key={code} style={{ gridColumn: col + 1, gridRow: row + 1 }} className={`s${shade(n, most)}`} aria-pressed={chosen === name} aria-label={`${name}: ${n}`} onPointerEnter={() => setOver(name)} onFocus={() => setOver(name)} onBlur={() => setOver(null)} onClick={() => onPick(chosen === name ? "" : name)}>{code}</button>
        ); })}
      </div>
      <Scale most={most} />
    </Frame>
  );
}

export function Hours({ data }: { data: number[][] }) {
  const { t, weekday, number } = useI18n();
  const [over, setOver] = useState<[number, number] | null>(null);
  const most = Math.max(...data.flat(), 1);
  const hour = (h: number) => `${h % 12 || 12} ${h % 24 < 12 ? "am" : "pm"}`;
  let peak: [number, number] = [0, 0];
  data.forEach((row, d) => row.forEach((n, h) => { if (n > data[peak[0]][peak[1]]) peak = [d, h]; }));
  const [d, h] = over ?? peak;
  return (
    <Frame title={t("live.byHour")} note={t("live.indiaTime")}>
      <p className="readout"><strong>{weekday(d)}, {hour(h * 3)} – {hour(h * 3 + 3)}</strong> {t(data[d][h] === 1 ? "live.report1" : "live.reportN", { n: number(data[d][h]) })}</p>
      <table className="hours" onPointerLeave={() => setOver(null)}>
        <thead><tr><td />{Array.from({ length: 8 }, (_, i) => <th key={i} scope="col">{hour(i * 3)}</th>)}</tr></thead>
        <tbody>{data.map((row, r) => <tr key={r}><th scope="row">{weekday(r)}</th>{row.map((n, c) => <td key={c} className={`s${shade(n, most)}`} onPointerEnter={() => setOver([r, c])}><span className="sr">{n}</span></td>)}</tr>)}</tbody>
      </table>
      <Scale most={most} />
    </Frame>
  );
}
