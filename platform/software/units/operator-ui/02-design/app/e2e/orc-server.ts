// Starts the SW-ORC simulator (`mcore-orc serve --sim`) for the e2e tests: one cell per Playwright project, with test
// users and the web build mounted at / (SW-UI-R03 web app served by the cell). Python: $MCORE_ORC_PY or python3.
import { spawn, spawnSync, type ChildProcess } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
export const APP_DIR = resolve(here, "..");
export const ORC_DIR = resolve(APP_DIR, "../../../orchestrator/02-design/orc");
export const PY = process.env.MCORE_ORC_PY ?? "python3";

export const USERS: Record<string, { password: string; role: string }> = {
  op: { password: "pw-op-e2e", role: "operator" },
  op2: { password: "pw-op2-e2e", role: "operator" },
  eng: { password: "pw-eng-e2e", role: "engineer" },
  view: { password: "pw-view-e2e", role: "viewer" },
};

export const PORTS = { web: 8790, electron: 8791 } as const;

export function cellUrl(project: keyof typeof PORTS): string {
  return `http://127.0.0.1:${PORTS[project]}`;
}

function env(): NodeJS.ProcessEnv {
  return { ...process.env, PYTHONPATH: [ORC_DIR, process.env.PYTHONPATH].filter(Boolean).join(delimiter), PYTHONUNBUFFERED: "1" };
}

export function writeUsers(dataDir: string): void {
  mkdirSync(dataDir, { recursive: true });
  const code = [
    "import sys, json, pathlib",
    "from mcore_orc.auth import Auth",
    "users = json.loads(sys.argv[2])",
    "[Auth.write_user(pathlib.Path(sys.argv[1]) / 'users.yaml', u, v['password'], v['role']) for u, v in users.items()]",
  ].join("\n");
  const r = spawnSync(PY, ["-c", code, dataDir, JSON.stringify(USERS)], { env: env(), encoding: "utf8" });
  if (r.status !== 0) throw new Error(`could not write SW-ORC users: ${r.stderr}`);
}

export async function startCell(project: keyof typeof PORTS): Promise<ChildProcess> {
  return startCellAt(project, PORTS[project]);
}

/** A fresh simulated cell (own data folder, test users) on `port`; resolves once /health answers. */
export async function startCellAt(
  name: string,
  port: number,
  extraEnv: Record<string, string> = {},
): Promise<ChildProcess> {
  const data = join(APP_DIR, "e2e", ".orc-data", name);
  rmSync(data, { recursive: true, force: true });
  writeUsers(data);
  const p = spawn(
    PY,
    ["-m", "mcore_orc.cli", "serve", "--sim", "--host", "127.0.0.1", "--port", String(port), "--speed", "1", "--data", data, "--ui-dir", join(APP_DIR, "out")],
    { env: { ...env(), ...extraEnv }, stdio: ["ignore", "pipe", "pipe"], cwd: ORC_DIR },
  );
  let log = "";
  p.stdout?.on("data", (d: Buffer) => (log += d.toString()));
  p.stderr?.on("data", (d: Buffer) => (log += d.toString()));
  const url = `http://127.0.0.1:${port}`;
  const t0 = Date.now();
  while (Date.now() - t0 < 300_000) { // twin build + start-up validation; slow on a loaded workstation
    if (p.exitCode !== null) throw new Error(`SW-ORC exited (${p.exitCode}):\n${log}`);
    try {
      const r = await fetch(`${url}/api/v1/health`);
      if (r.ok) return p;
    } catch {
      /* starting */
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  await stopCell(p);
  throw new Error(`SW-ORC did not start on ${url}:\n${log}`);
}

/** Stop a simulator: SIGTERM, then SIGKILL after 5 s (uvicorn with open WebSocket streams can ignore SIGTERM, which
 * left orphan servers behind after earlier runs). */
export async function stopCell(p: ChildProcess): Promise<void> {
  if (p.exitCode !== null || p.signalCode !== null) return;
  const done = new Promise<void>((r) => p.once("exit", () => r()));
  p.kill("SIGTERM");
  const t = setTimeout(() => p.kill("SIGKILL"), 5_000);
  await done;
  clearTimeout(t);
}
