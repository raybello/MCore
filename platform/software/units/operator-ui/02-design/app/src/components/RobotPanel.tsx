"use client";
import { Bot } from "lucide-react";
import { deg, jointUse, mm } from "@/lib/format";
import { useApp } from "./context";
import { useFrame } from "./Workbench";

/** Joint values with their limits (teach-pendant view) and the TCP in the World (bench) frame. */
export function RobotPanel() {
  const f = useFrame(15);
  const arm = useApp((s) => s.arm);
  const joints = f?.arm.joints_deg ?? [];
  return (
    <section className="panel" aria-label="Joint values and TCP">
      <div className="panel-h">
        <Bot aria-hidden /> Joint values and TCP
        <span className="actions muted" style={{ fontWeight: 400 }}>
          reBot B601-DM
        </span>
      </div>
      <div className="panel-b col" data-testid="joint-panel">
        {(arm?.joints ?? []).map((j, i) => {
          const q = joints[i] ?? 0;
          const [lo, hi] = j.limits_deg;
          const u = jointUse(q, lo, hi, 10);
          const softLo = ((10) / (hi - lo)) * 100;
          return (
            <div className="joint" key={j.name} title={`${j.name}: limits ${lo} .. ${hi} deg (joint margin rule 10 deg)`}>
              <span className="mono">{j.name}</span>
              <div className={`jbar ${u.nearLimit ? "near" : ""}`}>
                <div className="soft" style={{ left: 0, width: `${softLo}%` }} />
                <div className="soft" style={{ right: 0, width: `${softLo}%` }} />
                <div className="tick" style={{ left: `calc(${u.frac * 100}% - 1px)` }} />
              </div>
              <span className="mono" data-testid={`joint-${i + 1}`} style={{ textAlign: "right" }}>
                {deg(q)}
              </span>
            </div>
          );
        })}
        <table className="kv">
          <tbody>
            {(["X", "Y", "Z"] as const).map((ax, i) => (
              <tr key={ax}>
                <th>TCP {ax} (World)</th>
                <td data-testid={`tcp-${ax.toLowerCase()}`}>{f ? mm(f.arm.tcp_mm[i]) : "-"}</td>
              </tr>
            ))}
            <tr>
              <th>Tool on flange</th>
              <td>{f?.arm.tool ?? "-"}</td>
            </tr>
            <tr>
              <th>Speed class / parked</th>
              <td>
                {f?.arm.speed_class ?? "-"} / {f ? (f.arm.parked ? "parked" : f.arm.moving ? "moving" : "stopped") : "-"}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}
