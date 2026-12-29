import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api, type ApiKey, type Session } from "../api";
import { Trend } from "../components/Charts";
import { useI18n } from "../i18n";

export function Account({ user, setUser }: { user: Session | null; setUser: (s: Session | null) => void }) {
  return user ? <Settings user={user} setUser={setUser} /> : <SignIn done={setUser} />;
}

function SignIn({ done }: { done: (s: Session) => void }) {
  const { problem } = useI18n();
  const [isNew, setNew] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true); setError("");
    try { done(await api<Session>(`/auth/${isNew ? "register" : "login"}`, { method: "POST", body: { email: form.get("email"), password: form.get("password") } })); } catch (err) { setError(problem(err)); setBusy(false); }
  };
  return (
    <main id="main" className="wrap band narrow" lang="en">
      <h1>{isNew ? "Create an account" : "Log in"}</h1>
      <p className="lead">Checking and reporting never need an account. This is for developers who want API keys, and for moderators.</p>
      <form className="stack" onSubmit={submit}>
        <label>Email<input name="email" type="email" required autoComplete="email" /></label>
        <label>Password<input name="password" type="password" required minLength={10} autoComplete={isNew ? "new-password" : "current-password"} aria-describedby="rule" /></label>
        <p id="rule" className="quiet">At least 10 characters.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="actions"><button className="primary" disabled={busy}>{isNew ? "Create account" : "Log in"}</button><button type="button" className="link" onClick={() => { setNew(!isNew); setError(""); }}>{isNew ? "I already have an account" : "Create an account"}</button></div>
      </form>
    </main>
  );
}

function Settings({ user, setUser }: { user: Session; setUser: (s: Session | null) => void }) {
  const { problem, ago } = useI18n();
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [usage, setUsage] = useState<[string, number][]>([]);
  const [made, setMade] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(() => {
    Promise.all([api<ApiKey[]>("/keys"), api<[string, number][]>("/keys/usage")]).then(([k, u]) => { setKeys(k); setUsage(u); })
      .catch((e) => { if (localStorage.getItem("scamtrace.session") === null) setUser(null); else setError(problem(e)); });
  }, []);
  useEffect(load, [load]);
  const act = (work: (form: FormData) => Promise<void>) => async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = e.currentTarget; setError(""); setNote("");
    try { await work(new FormData(form)); form.reset(); } catch (err) { setError(problem(err)); }
  };
  return (
    <main id="main" className="wrap band narrow" lang="en">
      <h1>Account</h1>
      <p className="lead">{user.email} <button className="link" onClick={() => setUser(null)}>Log out</button></p>
      {error && <p className="error" role="alert">{error}</p>}{note && <p className="done" role="status">{note}</p>}
      <h2>API keys</h2>
      <p>Use a key to check messages from your own app. <Link to="/developers">See how</Link>.</p>
      {made && <div className="notice column" role="status"><strong>Copy your key now. It is shown only once.</strong><code>{made}</code></div>}
      <form className="inline" onSubmit={act(async (f) => { setMade((await api<{ key: string }>("/keys", { method: "POST", body: { name: f.get("name") } })).key); load(); })}><label>Name for the new key<input name="name" required maxLength={60} placeholder="My shop app" /></label><button>Create key</button></form>
      {keys.length > 0 && <><div className="scroll"><table><thead><tr><th>Name</th><th>Key</th><th>Calls</th><th>Last used</th><th /></tr></thead><tbody>{keys.map((k) => <tr key={k.id}><td>{k.name}</td><td><code>{k.prefix}…</code></td><td>{k.calls}</td><td>{k.last_used_at ? ago(k.last_used_at) : "Never"}</td><td><button className="link" onClick={() => confirm(`Delete "${k.name}"? Apps using it will stop working.`) && api(`/keys/${k.id}`, { method: "DELETE" }).then(load).catch((e) => setError(problem(e)))}>Delete</button></td></tr>)}</tbody></table></div>
        {usage.length > 0 && <Trend title="Calls per day" data={usage} />}</>}
      <details><summary>Change password</summary><form className="stack" onSubmit={act(async (f) => { setUser(await api<Session>("/auth/password", { method: "POST", body: { current: f.get("current"), new: f.get("new") } })); setNote("Password changed. Other devices are logged out."); })}><label>Current password<input name="current" type="password" required autoComplete="current-password" /></label><label>New password, at least 10 characters<input name="new" type="password" required minLength={10} autoComplete="new-password" /></label><button>Change password</button></form></details>
      <details><summary>Delete account</summary><p>This removes your account and API keys at once. Reports you made stay, because nothing in them points to you.</p><form className="stack" onSubmit={act(async (f) => { await api("/auth/me", { method: "DELETE", body: { password: f.get("password") } }); setUser(null); })}><label>Your password<input name="password" type="password" required autoComplete="current-password" /></label><button className="danger">Delete account</button></form></details>
    </main>
  );
}
