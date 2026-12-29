import { useCallback, useEffect, useState } from "react";
import { api, type Campaign } from "../api";
import { KindIcon } from "../categories";
import { useI18n } from "../i18n";

type Entry = { at: string; actor: string; action: string; note: string | null };
type Mistake = { id: string; verdict: string; score: number; text: string; at: string };

export function Review() {
  const { problem, ago, full } = useI18n();
  const [items, setItems] = useState<Campaign[] | null>(null);
  const [history, setHistory] = useState<Entry[]>([]);
  const [mistakes, setMistakes] = useState<Mistake[]>([]);
  const [error, setError] = useState("");
  const load = useCallback(() => { Promise.all([api<Campaign[]>("/moderation/queue"), api<Entry[]>("/moderation/history"), api<Mistake[]>("/moderation/feedback")]).then(([q, h, f]) => { setItems(q); setHistory(h); setMistakes(f); }).catch((e) => setError(problem(e))); }, []);
  useEffect(load, [load]);
  const decide = (id: string, decision: string) => api(`/moderation/campaigns/${id}`, { method: "POST", body: { decision } }).then(load).catch((e) => setError(problem(e)));
  return (
    <main id="main" className="wrap band" lang="en">
      <h1>Review reports</h1><p className="lead">Confirm real scams to publish them now. Dismiss jokes, mistakes and genuine messages to hide them.</p>
      {error && <p className="error" role="alert">{error}</p>}{items?.length === 0 && <p>Nothing to review.</p>}
      <ul className="campaigns">{items?.map((c) => <li key={c.id} className="campaign"><KindIcon id={c.category} /><div className="what"><strong>{c.category_name.en}</strong><p className="whole" dir="auto">{c.sample_text}</p></div><div className="count"><span>{c.reporter_count} people</span><span>{ago(c.last_seen)}, {c.public ? "public" : "not public"}</span></div><div className="actions"><button onClick={() => decide(c.id, "confirmed")}>Confirm</button><button onClick={() => decide(c.id, "dismissed")}>Dismiss</button></div></li>)}</ul>
      {mistakes.length > 0 && <><h2>Results people called wrong</h2><div className="scroll"><table><thead><tr><th>We said</th><th>Score</th><th>Message</th><th>When</th></tr></thead><tbody>{mistakes.map((m) => <tr key={m.id}><td>{m.verdict}</td><td>{m.score}</td><td>{m.text}</td><td>{ago(m.at)}</td></tr>)}</tbody></table></div></>}
      {history.length > 0 && <><h2>Decisions</h2><div className="scroll"><table><thead><tr><th>When</th><th>Who</th><th>Decision</th><th>Message</th></tr></thead><tbody>{history.map((h, i) => <tr key={i}><td>{full(h.at)}</td><td>{h.actor}</td><td>{h.action}</td><td>{h.note}</td></tr>)}</tbody></table></div></>}
    </main>
  );
}
