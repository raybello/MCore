// PackML (ISA-TR88.00.02-2022) state model as SW-ORC implements it (SW-ORC design §2.1; SW-UI-R06, R16, R19).
import type { CellStatus, PackMLMode, Role } from "@/types/api";

/** The 17 base states in the order the guided view lists them (the run path first, then the exception paths). */
export const PACKML_STATES = [
  "Stopped",
  "Resetting",
  "Idle",
  "Starting",
  "Execute",
  "Completing",
  "Complete",
  "Holding",
  "Held",
  "Unholding",
  "Suspending",
  "Suspended",
  "Unsuspending",
  "Stopping",
  "Aborting",
  "Aborted",
  "Clearing",
] as const;
export type PackMLState = (typeof PACKML_STATES)[number];

/** The production path an operator walks in guided mode. */
export const GUIDED_PATH: PackMLState[] = ["Stopped", "Resetting", "Idle", "Starting", "Execute", "Completing", "Complete"];

/** Acting states end on State Complete; wait states wait for a command (ISA-TR88.00.02 §5). */
export const ACTING_STATES = new Set<string>([
  "Resetting",
  "Starting",
  "Completing",
  "Holding",
  "Unholding",
  "Suspending",
  "Unsuspending",
  "Stopping",
  "Aborting",
  "Clearing",
]);

export type StateTone = "neutral" | "active" | "ok" | "warn" | "fault";

export function stateTone(state: string): StateTone {
  if (state === "Execute") return "ok";
  if (state === "Complete" || state === "Idle") return "active";
  if (state === "Held" || state === "Holding" || state === "Suspended" || state === "Suspending" || state === "Unholding")
    return "warn";
  if (state === "Aborted" || state === "Aborting") return "fault";
  return "neutral";
}

export const MODES: PackMLMode[] = ["Production", "Manual", "Maintenance"];

/** The UI names of the modes (SW-ORC D2: Maintenance = SYS-016 development mode). */
export const MODE_LABEL: Record<PackMLMode, string> = {
  Production: "Production (guided)",
  Manual: "Manual (advanced)",
  Maintenance: "Maintenance (development mode)",
};

export const ROLE_RANK: Record<Role, number> = { viewer: 0, operator: 1, engineer: 2 };

export interface SessionView {
  role: Role | null;
  holdsLock: boolean;
}

export type GateReason = "ok" | "role" | "lock" | "state" | "mode" | "offline";

export interface Gate {
  enabled: boolean;
  reason: GateReason;
  hint: string;
}

const HINT: Record<GateReason, string> = {
  ok: "",
  role: "needs the operator role",
  lock: "take control first (control lock)",
  state: "not allowed in this PackML state",
  mode: "not allowed in this unit mode",
  offline: "not connected to the cell",
};

function gate(reason: GateReason): Gate {
  return { enabled: reason === "ok", reason, hint: HINT[reason] };
}

/** A command needs: a live link, operator role, the control lock, and SW-ORC listing it as allowed (SW-UI-R19). */
export function commandGate(cmd: string, status: CellStatus | null, s: SessionView, online: boolean): Gate {
  if (!online || status === null) return gate("offline");
  if (s.role === null || ROLE_RANK[s.role] < ROLE_RANK.operator) return gate("role");
  if (!s.holdsLock) return gate("lock");
  if (!status.packml.allowed_commands.includes(cmd)) return gate("state");
  return gate("ok");
}

/** Start of a run: Idle + lock + role, and the mode that SW-ORC requires for the kind of run (design §10.2). */
export function startGate(kind: "recipe" | "sequence", status: CellStatus | null, s: SessionView, online: boolean): Gate {
  if (!online || status === null) return gate("offline");
  if (s.role === null || ROLE_RANK[s.role] < ROLE_RANK.operator) return gate("role");
  if (!s.holdsLock) return gate("lock");
  const mode = status.packml.mode;
  if (kind === "recipe" && mode !== "Production") return gate("mode");
  if (kind === "sequence" && mode === "Production") return gate("mode");
  if (status.packml.state !== "Idle" && status.packml.state !== "Stopped" && status.packml.state !== "Complete")
    return gate("state");
  return gate("ok");
}

/** Mode changes only in Stopped, Idle or Aborted (SW-ORC design §2.1). Maintenance additionally needs the key switch. */
export function modeGate(mode: PackMLMode, status: CellStatus | null, s: SessionView, online: boolean): Gate {
  if (!online || status === null) return gate("offline");
  if (s.role === null || ROLE_RANK[s.role] < ROLE_RANK.operator) return gate("role");
  if (!s.holdsLock) return gate("lock");
  if (!["Stopped", "Idle", "Aborted"].includes(status.packml.state)) return gate("state");
  if (mode === "Maintenance" && status.safety.inputs?.key_dev_mode !== true)
    return { enabled: false, reason: "mode", hint: "development mode needs the hardware key switch in MAINT" };
  return gate("ok");
}

/** Action allowed in the current mode per the action catalogue (GET /actions `modes`). */
export function actionAllowed(modes: PackMLMode[], status: CellStatus | null): boolean {
  return status !== null && modes.includes(status.packml.mode);
}
