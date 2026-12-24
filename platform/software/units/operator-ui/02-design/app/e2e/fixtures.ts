// One `page` fixture for both projects: the web build in headless Chromium, or the Electron build (app:// protocol).
import { _electron as electron, chromium, expect, test as base, type ElectronApplication, type Page } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { APP_DIR, USERS, cellUrl, type PORTS } from "./orc-server";

type Cell = keyof typeof PORTS;

export interface WorkerFixtures {
  cell: Cell;
  cellUrl: string;
  downloads: string;
  app: Page;
}

/** Worker-scoped: one app and one logged-in session per project, driven through the flows in order. */
export const test = base.extend<object, WorkerFixtures>({
  cell: [
    async ({}, use, info) => {
      await use((info.project.metadata as { cell: Cell }).cell);
    },
    { scope: "worker" },
  ],
  cellUrl: [
    async ({ cell }, use) => {
      await use(cellUrl(cell));
    },
    { scope: "worker" },
  ],
  downloads: [
    async ({}, use) => {
      await use(mkdtempSync(join(tmpdir(), "mcore-ui-e2e-")));
    },
    { scope: "worker" },
  ],
  app: [
    async ({ cell, downloads }, use) => {
      if (cell === "electron") {
        const app: ElectronApplication = await electron.launch({
          // CI runners have no configured SUID sandbox helper; locally the Chromium sandbox stays on
          args: [APP_DIR, ...(process.env.CI ? ["--no-sandbox"] : [])],
          cwd: APP_DIR,
          env: { ...process.env, MCORE_CELL_URL: cellUrl(cell), MCORE_E2E_DIR: downloads, MCORE_WIN_W: "1600", MCORE_WIN_H: "960" },
        });
        const page = await app.firstWindow();
        await use(page);
        await app.close();
      } else {
        const browser = await chromium.launch({ args: glArgs() });
        const ctx = await browser.newContext({ viewport: { width: 1600, height: 960 }, acceptDownloads: true });
        const page = await ctx.newPage();
        await page.goto(`${cellUrl(cell)}/`);
        await use(page);
        await browser.close();
      }
    },
    { scope: "worker" },
  ],
});

export { expect };

/**
 * WebGL for the headless Chromium: software (SwiftShader) on CI runners, which have no GPU; on a Mac outside CI the
 * Apple GPU through ANGLE Metal: SwiftShader drew the 558k-triangle cell on 6+ cores there and pushed the shared
 * workstation's load past 15 (AGENTS.md 7a).
 */
export function glArgs(): string[] {
  return process.platform === "darwin" && !process.env.CI ? ["--use-angle=metal"] : ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"];
}

export async function login(page: Page, user = "op"): Promise<void> {
  const u = USERS[user]!;
  await page.getByTestId("login-user").fill(user);
  await page.getByTestId("login-password").fill(u.password);
  await page.getByTestId("login-submit").click();
  await expect(page.getByTestId("workbench")).toBeVisible();
  await expect(page.getByTestId("link-state")).toContainText("Live");
}

export async function takeControl(page: Page, user = "op"): Promise<void> {
  await page.getByTestId("take-control").click();
  await expect(page.getByTestId("lock-holder")).toContainText(`Control: ${user}`);
}

/** A second client straight on the API (another operator), for the take-over flow. */
export async function apiSession(base: string, user: string): Promise<{ token: string; post: (path: string, body?: unknown) => Promise<unknown> }> {
  const r = await fetch(`${base}/api/v1/auth/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ username: user, password: USERS[user]!.password }),
  });
  const { token } = (await r.json()) as { token: string };
  return {
    token,
    post: async (path, body) => {
      const x = await fetch(`${base}/api/v1${path}`, {
        method: "POST",
        headers: { "content-type": "application/json", authorization: `Bearer ${token}` },
        body: JSON.stringify(body ?? {}),
      });
      return (await x.json()) as unknown;
    },
  };
}

/**
 * Put a served cell back to the state the flows start from (Production, no run, nobody holding the lock), through an
 * engineer session. Runs before each attempt of the flows: a retry after a failure otherwise starts on the state the
 * failed attempt left (mode Manual, the lock with another operator), and fails for that reason alone.
 */
export async function resetCell(base: string): Promise<void> {
  const eng = await apiSession(base, "eng");
  const get = async (path: string) =>
    (await (await fetch(`${base}/api/v1${path}`, { headers: { authorization: `Bearer ${eng.token}` } })).json()) as { packml: { state: string; mode: string } };
  await eng.post("/control/acquire", { force: true });
  let st = (await get("/status")).packml;
  if (["Execute", "Held", "Holding", "Unholding", "Starting", "Suspended"].includes(st.state)) await eng.post("/command", { command: "Abort" });
  for (let i = 0; i < 60 && (st = (await get("/status")).packml).state === "Aborting"; i++) await new Promise((r) => setTimeout(r, 500));
  if (st.state === "Aborted") await eng.post("/command", { command: "Clear" });
  if (st.mode !== "Production") await eng.post("/mode", { mode: "Production" });
  await eng.post("/control/release");
}

export async function viewStats(page: Page): Promise<{ red: string[]; amber: string[]; parts: number; bodies: number; triangles: number; fps: number }> {
  return page.evaluate(() => (window.__mcore!.view as { stats(): { red: string[]; amber: string[]; parts: number; bodies: number; triangles: number; fps: number } }).stats());
}

export async function bodyMatrix(page: Page, name: string): Promise<number[]> {
  return page.evaluate((n) => {
    const v = window.__mcore!.view as { scene: { getObjectByName(x: string): { matrix: { elements: number[] } } | undefined } };
    return [...(v.scene.getObjectByName(n)?.matrix.elements ?? [])];
  }, name);
}

export async function packml(page: Page): Promise<string> {
  return (await page.getByTestId("packml-state").textContent())?.trim() ?? "";
}
