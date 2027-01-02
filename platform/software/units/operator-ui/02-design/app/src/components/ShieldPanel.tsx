"use client";
import { Cpu, ShieldAlert, ShieldCheck, ShieldOff } from "lucide-react";
import type { OrcShieldSummary, ShieldStatus, ShieldTelemetry } from "@/types/api";
import { clearanceMarginText, marginTone, policyLabel, shieldLabel, shieldTone, slipMarginText } from "@/lib/shield";
import { useApp } from "./context";
import { useFrame } from "./Workbench";

function ShieldIcon({ status }: { status: ShieldStatus | undefined }) {
  if (status === "hold") return <ShieldOff aria-hidden />;
  if (status === "fallback") return <ShieldAlert aria-hidden />;
  return <ShieldCheck aria-hidden />;
}

/**
 * Live runtime safety shield and policy telemetry panel (MCORE-269).
 *
 * Shows the active timing/policy version and stage, live shield verdict (`PASS` / `FALLBACK` /
 * `HOLD` with reason code), live clearance margin, and wafer friction-cone slip margin.
 * Software motion verifier only — hardware safety chains (`ELC-PWR`, `SAF-HAZ`, ICD-09) remain
 * independent and non-overridable.
 */
export function ShieldTelemetryPanel() {
  const f = useFrame(10);
  const status = useApp((s) => s.status);
  const sh: ShieldTelemetry | undefined = f?.shield ?? status?.shield;
  const st: ShieldStatus = sh?.status ?? "idle";
  const tone = shieldTone(st);

  return (
    <section className="panel" aria-label="Runtime safety shield and policy" data-testid="shield-panel">
      <div className="panel-h">
        <Cpu aria-hidden /> Runtime shield &amp; policy
        <span className={`actions txt tone-${tone}`} data-testid="shield-status" data-status={st}>
          <ShieldIcon status={st} /> {shieldLabel(st)}
        </span>
      </div>
      <div className="panel-b col">
        <table className="kv">
          <tbody>
            <tr>
              <th>Active timing / policy</th>
              <td className="mono" data-testid="shield-policy" style={{ whiteSpace: "normal" }}>
                {policyLabel(sh)}
              </td>
            </tr>
            <tr>
              <th>Shield status</th>
              <td className={`tone-${tone}`} data-testid="shield-reason" style={{ whiteSpace: "normal" }}>
                {shieldLabel(st)} · {sh?.reason_code ?? "IDLE"}
                {sh?.detail && st !== "idle" ? ` — ${sh.detail}` : ""}
              </td>
            </tr>
            <tr>
              <th>Live clearance margin</th>
              <td className={marginTone(sh?.clearance_margin_mm, 2.0)} data-testid="shield-clearance">
                {clearanceMarginText(sh?.clearance_margin_mm)}
              </td>
            </tr>
            <tr>
              <th>Live slip margin</th>
              <td className={marginTone(sh?.slip_margin, 0.2)} data-testid="shield-slip">
                {slipMarginText(sh?.slip_margin, sh?.eta_fric_max)}
              </td>
            </tr>
            <tr>
              <th>Decisions / fallbacks / holds</th>
              <td className="mono" data-testid="shield-counts">
                {sh ? `${sh.decisions} / ${sh.fallbacks} / ${sh.holds}` : "0 / 0 / 0"}
              </td>
            </tr>
          </tbody>
        </table>
        <span className="muted" style={{ fontSize: 11 }} title={sh?.safety_disclaimer}>
          Software verifier only (not IEC/UL 61010-1); ELC-PWR / SAF-HAZ interlocks stay independent.
        </span>
      </div>
    </section>
  );
}

/**
 * Dry-run preview shield summary rendered inside the Production (guided) panel (MCORE-269).
 *
 * Displays the dry-run timing/policy version & stage, shield verdict (`PASS` / `FALLBACK` / `HOLD`
 * with reason), tightest clearance margin, and wafer friction-cone slip margin before any run starts.
 */
export function DryRunShieldPreview({ shield }: { shield: OrcShieldSummary | null | undefined }) {
  if (!shield) return null;
  const tone = shieldTone(shield.status);
  return (
    <div
      className="col"
      data-testid="dryrun-shield-preview"
      data-status={shield.status}
      style={{
        padding: "6px 8px",
        border: "1px solid var(--c-border)",
        borderRadius: "var(--radius-sm)",
        background: "var(--c-surface2)",
        fontSize: 12,
        gap: 4,
      }}
    >
      <div className="row wrap">
        <span className={`txt tone-${tone}`} data-testid="dryrun-shield-status" data-status={shield.status}>
          <ShieldIcon status={shield.status} /> Shield {shieldLabel(shield.status)} · {shield.reason_code}
        </span>
        <span className="mono muted" data-testid="dryrun-shield-policy">
          {policyLabel(shield)}
        </span>
      </div>
      <div className="row wrap" data-testid="dryrun-shield-margins">
        <span className={marginTone(shield.clearance_margin_mm, 2.0)}>
          Clearance {clearanceMarginText(shield.clearance_margin_mm)}
        </span>
        <span className="muted">·</span>
        <span className={marginTone(shield.slip_margin, 0.2)}>
          Slip margin {slipMarginText(shield.slip_margin, shield.eta_fric_max)}
        </span>
        <span className="muted">
          · {shield.decisions} checks ({shield.fallbacks} fallback, {shield.holds} hold)
        </span>
      </div>
    </div>
  );
}
