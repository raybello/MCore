"use client";
import { ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { useActions, useApp } from "./context";

/** Shown to the control-lock holder when another client asks for control: 10 s to refuse (SW-ORC-R31, SW-UI-R30). */
export function TakeoverDialog() {
  const control = useApp((s) => s.control);
  const a = useActions();
  const [, tick] = useState(0);
  useEffect(() => {
    const t = setInterval(() => tick((x) => x + 1), 250);
    return () => clearInterval(t);
  }, []);
  if (!control?.you || !control.pending_request_by) return null;
  const left = a.takeoverSecondsLeft() ?? 10;
  return (
    <div className="modal-bg" role="dialog" aria-modal="true" aria-label="Take-over request" data-testid="takeover-dialog">
      <div className="modal">
        <div className="panel-h">
          <ShieldAlert aria-hidden /> Take-over request
        </div>
        <div className="panel-b col">
          <p>
            <b>{control.pending_request_by}</b> asks for control of the cell. Control passes to them in <b className="mono">{left} s</b> unless you refuse.
          </p>
          <div className="row">
            <button className="btn danger" data-testid="takeover-refuse" onClick={() => void a.respond(false)}>
              Refuse
            </button>
            <button className="btn primary" data-testid="takeover-allow" onClick={() => void a.respond(true)}>
              Hand over now
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
