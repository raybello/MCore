"use client";
import { CircleCheck, Info, OctagonX, TriangleAlert, X } from "lucide-react";
import { useEffect } from "react";
import { useActions, useApp } from "./context";

/** Messages: every SW-ORC refusal is shown with its field paths and reasons (SW-UI-R19). */
export function Toasts() {
  const msgs = useApp((s) => s.messages);
  const a = useActions();
  useEffect(() => {
    // short-lived: field errors also stay in their panel; the newest two are shown
    const timers = msgs.slice(-2).map((m) => setTimeout(() => a.dismiss(m.id), m.tone === "error" ? 15000 : m.tone === "warn" ? 8000 : 4000));
    return () => timers.forEach(clearTimeout);
  }, [msgs, a]);
  return (
    <div className="toasts" aria-live="polite">
      {msgs.slice(-2).map((m) => (
        <div key={m.id} className={`toast ${m.tone}`} role={m.tone === "error" ? "alert" : "status"} data-testid={`toast-${m.tone}`}>
          {m.tone === "error" ? <OctagonX className="txt-red" /> : m.tone === "warn" ? <TriangleAlert className="txt-amber" /> : m.tone === "ok" ? <CircleCheck className="txt-ok" /> : <Info />}
          <div className="grow">
            <div>{m.text}</div>
            {m.errors && m.errors.length > 0 && (
              <ul className="errlist">
                {m.errors.slice(0, 8).map((e, i) => (
                  <li key={i}>
                    <span className="path">{e.path}</span> {e.reason}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <button className="btn ghost icon" aria-label="Dismiss" onClick={() => a.dismiss(m.id)}>
            <X />
          </button>
        </div>
      ))}
    </div>
  );
}
