import { Copy } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

// This page is in English: code, field names and errors are English too.
const code = {
  curl: (o: string) => `curl ${o}/api/v1/check \\\n  -H "X-API-Key: YOUR_KEY" \\\n  -H "Content-Type: application/json" \\\n  -d '{"text": "Your account will be blocked, share OTP"}'`,
  Python: (o: string) => `import httpx\n\nresult = httpx.post(\n    "${o}/api/v1/check",\n    headers={"X-API-Key": "YOUR_KEY"},\n    json={"text": "Your account will be blocked, share OTP"},\n).json()\n\nprint(result["verdict"], result["score"])\nfor reason in result["reasons"]:\n    print("-", reason["title"]["en"])`,
  JavaScript: (o: string) => `const response = await fetch("${o}/api/v1/check", {\n  method: "POST",\n  headers: { "X-API-Key": "YOUR_KEY", "Content-Type": "application/json" },\n  body: JSON.stringify({ text: "Your account will be blocked, share OTP" }),\n});\nconst { verdict, score, reasons } = await response.json();`,
};
const ROUTES = [["POST", "/api/v1/check", "Check one message"], ["POST", "/api/v1/check/batch", "Check up to 50 messages, API key needed"], ["POST", "/api/v1/reports", "Report a scam message"], ["GET", "/api/v1/campaigns", "List public scams, with search and filters"], ["GET", "/api/v1/statistics", "Totals, trends, states and hours"], ["GET", "/api/v1/statistics/export.csv", "Daily totals for Excel or Power BI"], ["WS", "/ws/live", "New reports as they arrive"]];

export function Developers() {
  const [language, setLanguage] = useState<keyof typeof code>("curl");
  const [copied, setCopied] = useState(false);
  const text = code[language](location.origin);
  return (
    <main id="main" className="wrap band split" lang="en">
      <section>
        <h1>Scam checks for your own app</h1>
        <p className="lead">Send a message, get a verdict, a score from 0 to 100, and reasons in four languages. Messages are not saved.</p>
        <div className="actions"><Link className="button primary" to="/account">Get an API key</Link><a className="button" href="/docs">Open the full reference</a></div>
        <div className="codebox"><div className="segments" role="group" aria-label="Language">{(Object.keys(code) as (keyof typeof code)[]).map((l) => <button key={l} aria-pressed={l === language} onClick={() => { setLanguage(l); setCopied(false); }}>{l}</button>)}</div>
          <button className="link" onClick={() => navigator.clipboard?.writeText(text).then(() => setCopied(true))}><Copy size={16} aria-hidden="true" />{copied ? "Copied" : "Copy"}</button><pre>{text}</pre></div>
      </section>
      <aside>
        <div><h2>What you get back</h2><pre>{`{\n  "verdict": "high",\n  "score": 86,\n  "category": "bank",\n  "reasons": [\n    {\n      "id": "asks_secret",\n      "title": { "en": "Asks for a secret code" },\n      "spans": [[30, 39]]\n    }\n  ]\n}`}</pre></div>
        <div><h2>Limits</h2><p>120 checks a minute with a key, 30 without one. Over the limit you get status 429 and a Retry-After header.</p></div>
      </aside>
      <div className="wide"><h2>Endpoints</h2><div className="scroll"><table><tbody>{ROUTES.map(([method, path, what]) => <tr key={path}><td><code>{method}</code></td><td><code>{path}</code></td><td>{what}</td></tr>)}</tbody></table></div></div>
    </main>
  );
}
