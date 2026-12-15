// Control lock view logic (SW-UI-R13, R30; SW-ORC-R31): holder, pending take-over request, the 10 s refusal window.
import type { ControlState } from "@/types/api";

export const TAKEOVER_WAIT_S = 10;

export type LockView =
  | { kind: "free" }
  | { kind: "mine"; pendingBy: string | null }
  | { kind: "other"; holder: string; requested: boolean };

export function lockView(c: ControlState | null, requestedByMe: boolean): LockView {
  if (!c || c.holder === null) return { kind: "free" };
  if (c.you) return { kind: "mine", pendingBy: c.pending_request_by };
  return { kind: "other", holder: c.holder, requested: requestedByMe };
}

/** Seconds left for the holder to refuse a take-over, from when the request was first seen. */
export function refuseCountdown(firstSeenMs: number, nowMs: number): number {
  return Math.max(0, Math.ceil(TAKEOVER_WAIT_S - (nowMs - firstSeenMs) / 1000));
}

export function lockLabel(v: LockView, user: string | null): string {
  switch (v.kind) {
    case "free":
      return "Control free";
    case "mine":
      return `Control: ${user ?? "you"}`;
    case "other":
      return `Control: ${v.holder}`;
  }
}
