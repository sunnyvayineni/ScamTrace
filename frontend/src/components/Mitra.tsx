import { useEffect, useState, type ReactNode } from "react";
import calm from "../assets/mitra-calm.webp";
import careful from "../assets/mitra-careful.webp";
import cheer from "../assets/mitra-cheer.webp";
import hello from "../assets/mitra-hello.webp";
import look from "../assets/mitra-look.webp";
import stop from "../assets/mitra-stop.webp";

const POSES = { hello, look, stop, careful, calm, cheer };
export type Pose = keyof typeof POSES;

/** Mitra the elephant. All poses share one size, so changing pose never moves the page. */
export function Mitra({ pose, size, early }: { pose: Pose; size?: number; early?: boolean }) {
  const [seen, setSeen] = useState<Pose[]>([pose]);
  useEffect(() => { setSeen((old) => old.includes(pose) ? old : [...old, pose]); }, [pose]);
  return <span className="mitra" style={size ? { width: size } : undefined} aria-hidden="true">{seen.map((p) => <img key={p} src={POSES[p]} width={720} height={720} alt="" className={p === pose ? "now" : undefined} fetchPriority={early ? "high" : undefined} />)}</span>;
}

/** Fetches poses ahead of time, so Mitra reacts at once. */
export function useReady(...poses: Pose[]) {
  useEffect(() => { poses.forEach((p) => { new Image().src = POSES[p]; }); }, []);
}

export function Says({ pose, children, size = 150, big }: { pose: Pose; children: ReactNode; size?: number; big?: boolean }) {
  return <div className={big ? "says big" : "says"}><Mitra pose={pose} size={size} /><div className="speech">{children}</div></div>;
}
