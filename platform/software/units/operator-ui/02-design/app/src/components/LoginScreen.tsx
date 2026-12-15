"use client";
import { Cable, LogIn, Moon, Sun, Factory } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { desktop } from "./context";
import type { ThemeName } from "@/lib/tokens";

export function LoginScreen({
  onConnect,
  theme,
  onTheme,
}: {
  onConnect: (origin: string, user: string, password: string) => Promise<boolean>;
  theme: ThemeName;
  onTheme: (t: ThemeName) => void;
}) {
  const [cell, setCell] = useState("");
  const [user, setUser] = useState("");
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [found, setFound] = useState<string[]>([]);
  const d = desktop();

  useEffect(() => {
    if (d) void d.getCell().then((c) => setCell(c));
    else setCell(window.location.origin);
  }, [d]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      await onConnect(cell.replace(/\/$/, ""), user, pw);
    } catch (x) {
      setErr(x instanceof Error ? x.message : String(x));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <form className="card" onSubmit={(e) => void submit(e)} aria-label="Log in to the cell">
        <div className="row">
          <div className="brand">
            <Factory size={20} aria-hidden /> MCore Cell <span className="sub">Operator</span>
          </div>
          <button type="button" className="btn ghost icon" style={{ marginLeft: "auto" }} onClick={() => onTheme(theme === "dark" ? "light" : "dark")} aria-label="Toggle theme">
            {theme === "dark" ? <Sun /> : <Moon />}
          </button>
        </div>
        <div className="col">
          <label className="lbl" htmlFor="cell">Cell address (SW-ORC)</label>
          <input id="cell" data-testid="cell-url" className="field mono" value={cell} onChange={(e) => setCell(e.target.value)} disabled={!d} />
          {d ? (
            <div className="row wrap">
              <button type="button" className="btn" onClick={() => void d.discover().then(setFound)}>
                <Cable /> Find cell on USB-C / LAN
              </button>
              {found.map((f) => (
                <button type="button" key={f} className="btn ghost mono" onClick={() => setCell(f)}>
                  {f}
                </button>
              ))}
            </div>
          ) : (
            <span className="muted" style={{ fontSize: "var(--fs-xs)" }}>Web build: served by the cell PC; Ethernet, Wi-Fi or the USB-C link.</span>
          )}
        </div>
        <div className="col">
          <label className="lbl" htmlFor="user">User</label>
          <input id="user" data-testid="login-user" className="field" autoComplete="username" value={user} onChange={(e) => setUser(e.target.value)} />
        </div>
        <div className="col">
          <label className="lbl" htmlFor="pw">Password</label>
          <input id="pw" data-testid="login-password" className="field" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} />
        </div>
        {err && (
          <div className="chip tone-error" role="alert" style={{ height: "auto", padding: "4px 8px", whiteSpace: "normal" }}>
            {err}
          </div>
        )}
        <button className="btn primary" type="submit" disabled={busy || !user || !pw} data-testid="login-submit">
          <LogIn /> Log in
        </button>
      </form>
    </div>
  );
}
