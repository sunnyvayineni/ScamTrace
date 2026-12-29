export type Lang = "en" | "hi" | "te" | "ta";
export type Words = Record<Lang, string>;
export type Reason = { id: string; weight: number; title: Words; why: Words; spans: [number, number][] };
export type Verdict = "high" | "suspicious" | "low";
export type CheckResult = {
  score: number; verdict: Verdict; category: string | null; category_name: Words | null; reasons: Reason[];
  advice: Record<Lang, string[]>; caution: Words | null; limited_language: boolean; campaign_id: string | null;
};
export type Campaign = {
  id: string; category: string; category_name: Words; sample_text: string; report_count: number; reporter_count: number;
  first_seen: string; last_seen: string; last_day: number; rising: boolean; confirmed: boolean; is_demo: boolean; spark: number[]; public?: boolean;
};
export type CampaignDetail = Campaign & { daily: [string, number][]; states: [string, number][]; websites: string[]; reasons: Reason[] };
export type Statistics = {
  days: number; updated_at: string; reports: number; previous_reports: number; daily: [string, number][]; previous_daily: number[];
  categories: { id: string; name: Words; reports: number; previous: number }[]; states: { name: string; reports: number }[]; hours: number[][];
  checks: Record<Verdict, number>; campaigns: number; includes_demo: boolean;
};
export type LibraryItem = { id: string; name: Words; example: string; reasons: Reason[] };
export type Status = { working: boolean; parts: Record<"database" | "queue", { working: boolean; ms: number | null }>; version: string };
export type PracticeItem = { sender: string; text: string; is_scam: boolean; reasons: Reason[] };
export type Session = { token: string; email: string; role: string };
export type ApiKey = { id: string; name: string; prefix: string; calls: number; created_at: string; last_used_at: string | null };
export type LiveEvent = { type: "report" | "campaign"; category: string; state?: string | null; campaign_id?: string; reporters?: number; at: string };

const STORE = "scamtrace.session";
export const session = {
  read(): Session | null {
    try { return JSON.parse(localStorage.getItem(STORE) ?? "null"); } catch { return null; }
  },
  write(value: Session | null) {
    try { value ? localStorage.setItem(STORE, JSON.stringify(value)) : localStorage.removeItem(STORE); } catch { /* private window */ }
  },
};

export async function api<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const current = session.read();
  if (current) headers.Authorization = `Bearer ${current.token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { method: options.method ?? "GET", headers, body: options.body === undefined ? undefined : JSON.stringify(options.body) });
  } catch {
    throw new Error("offline");
  }
  if (response.status === 401 && current) session.write(null);
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((d) => d.msg).join(". ") : `Something went wrong (${response.status}). Try again.`);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
