import { useState } from "react";
import type { Reason } from "../api";
import { useI18n } from "../i18n";
import { cut } from "../marks";

/** The message with a highlighter over the suspicious words. The small numbers match the list of reasons. */
export function Marked({ text, reasons, active, onPick }: { text: string; reasons: Reason[]; active?: number | null; onPick?: (n: number | null) => void }) {
  return (
    <p className="marked" dir="auto">
      {cut(text, reasons).map((piece, i) => piece.notes.length === 0 ? <span key={i}>{piece.text}</span> : (
        <mark key={i} className={active && piece.notes.includes(active) ? "on" : undefined} onMouseEnter={() => onPick?.(piece.notes[0])} onMouseLeave={() => onPick?.(null)}>
          {piece.text}{piece.ends.length > 0 && <sup>{"\u2060" + piece.ends.join("\u00a0")}</sup>}
        </mark>
      ))}
    </p>
  );
}

export function Reasons({ reasons, active, onPick, few = 5 }: { reasons: Reason[]; active?: number | null; onPick?: (n: number | null) => void; few?: number }) {
  const { lang, t } = useI18n();
  const [all, setAll] = useState(false);
  return (
    <div>
      <ol className="reasons">
        {(all ? reasons : reasons.slice(0, few)).map((r, i) => (
          <li key={r.id} className={active === i + 1 ? "on" : undefined} onMouseEnter={() => onPick?.(i + 1)} onMouseLeave={() => onPick?.(null)}><strong>{r.title[lang]}</strong><p>{r.why[lang]}</p></li>
        ))}
      </ol>
      {reasons.length > few && !all && <button className="link" onClick={() => setAll(true)}>{t("result.more", { n: reasons.length - few })}</button>}
    </div>
  );
}
