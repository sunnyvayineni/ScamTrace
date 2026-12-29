import { BatteryFull, ChevronLeft, Pause, Play, Signal, Wifi } from "lucide-react";
import { useEffect, useState } from "react";
import type { LibraryItem } from "../api";
import { useI18n } from "../i18n";
import { Marked } from "./Marked";
import { Mitra, useReady } from "./Mitra";

const SENDERS: Record<string, string> = { bank: "VM-SBIBNK", bill: "+91 98••• ••210", family: "+91 87••• ••554" };
const STEPS = [900, 1900, 2000, 5200];      // waiting, message arrives, Mitra looks, Mitra speaks

/** A phone receiving a scam message, with Mitra standing beside it and reacting. */
export function PhoneDemo({ library }: { library: LibraryItem[] }) {
  const { t, lang, clock } = useI18n();
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const items = ["bank", "bill", "family"].flatMap((id) => library.find((i) => i.id === id) ?? []);
  const [which, setWhich] = useState(0);
  const [step, setStep] = useState(still ? 3 : 0);
  const [playing, setPlaying] = useState(!still);
  const [time, setTime] = useState(() => new Date().toISOString());
  useReady("hello", "look", "stop");
  useEffect(() => { const tick = setInterval(() => setTime(new Date().toISOString()), 10000); return () => clearInterval(tick); }, []);
  useEffect(() => {
    if (!playing || !items.length) return;
    const wait = setTimeout(() => { if (step < 3) setStep(step + 1); else { setStep(0); setWhich((which + 1) % items.length); } }, STEPS[step]);
    return () => clearTimeout(wait);
  }, [playing, step, which, items.length]);
  const item = items[which];
  return (
    <div className="stage">
      <span className="sun" aria-hidden="true" />
      <div className="device" role="img" aria-label={item ? `${t("demo.example")}: ${item.name[lang]}` : undefined}>
        <span className="key a" /><span className="key b" /><span className="key c" />
        <div className="glass">
          <div className="statusbar"><b>{clock(time)}</b><span><Signal size={13} /><Wifi size={13} /><BatteryFull size={16} /></span></div>
          <div className="thread"><ChevronLeft size={19} /><i>{(SENDERS[item?.id ?? "bank"])[0] === "+" ? "?" : "S"}</i><b>{SENDERS[item?.id ?? "bank"]}</b></div>
          <div className="texts" key={which}>
            <span className="when">{clock(time)}</span>
            {step === 0 && <span className="typing"><i /><i /><i /></span>}
            {step > 0 && item && <div className="text"><Marked text={item.example} reasons={step === 3 ? item.reasons.slice(0, 3) : []} /></div>}
          </div>
          {step === 3 && item && <div className="alert"><strong>{t("verdict.high")}</strong><span>{item.reasons[0].title[lang]}</span></div>}
        </div>
      </div>
      <Mitra pose={step === 3 ? "stop" : step === 2 ? "look" : "hello"} early />
      {!still && <button className="play" onClick={() => setPlaying(!playing)} aria-label={t(playing ? "demo.pause" : "demo.play")}>{playing ? <Pause size={16} /> : <Play size={16} />}</button>}
    </div>
  );
}
