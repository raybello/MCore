// Electron shell of the MCore operator app (SW-UI-R04, R24, R33). It loads the same Next.js static export as the web
// build through the app:// protocol (never file://), proxies app://mcore/api/v1/* to the connected cell (so the renderer
// is same-origin with its API), sets a strict Content-Security-Policy, locks navigation, denies permissions, and adds
// only desktop extras through the typed preload bridge: cell address and discovery, file save, PDF export.
import { app, BrowserWindow, dialog, ipcMain, net, protocol, session } from "electron";
import { existsSync, readFileSync, statSync, writeFileSync, mkdirSync } from "node:fs";
import { join, resolve } from "node:path";
import {
  APP_HOST,
  APP_ORIGIN,
  APP_SCHEME,
  contentSecurityPolicy,
  contentType,
  isApiPath,
  navigationAllowed,
  normalizeCell,
  proxyTarget,
  staticPath,
} from "./protocol";

const OUT = resolve(process.env.MCORE_UI_OUT ?? join(__dirname, "..", "out"));
const CONFIG = () => join(app.getPath("userData"), "cell.json");
const E2E_DIR = process.env.MCORE_E2E_DIR; // tests: save files there instead of opening dialogs

let cell = process.env.MCORE_CELL_URL ? normalizeCell(process.env.MCORE_CELL_URL) : "http://localhost:8000";
let scriptHashes: string[] = [];

protocol.registerSchemesAsPrivileged([
  { scheme: APP_SCHEME, privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } },
]);

function loadConfig(): void {
  if (process.env.MCORE_CELL_URL) return;
  try {
    const c = JSON.parse(readFileSync(CONFIG(), "utf8")) as { cell?: string };
    if (c.cell) cell = normalizeCell(c.cell);
  } catch {
    /* first start */
  }
}

function loadHashes(): void {
  try {
    scriptHashes = (JSON.parse(readFileSync(join(OUT, "csp.json"), "utf8")) as { scriptHashes: string[] }).scriptHashes;
  } catch {
    scriptHashes = [];
  }
}

async function handle(req: Request): Promise<Response> {
  const u = new URL(req.url);
  if (u.host !== APP_HOST) return new Response("not found", { status: 404 });
  if (isApiPath(u.pathname)) {
    const headers = new Headers(req.headers);
    headers.delete("origin");
    const init: RequestInit & { duplex?: string } = { method: req.method, headers, redirect: "manual" };
    if (req.method !== "GET" && req.method !== "HEAD") {
      init.body = await req.arrayBuffer();
    }
    try {
      return await net.fetch(proxyTarget(req.url, cell), init);
    } catch (e) {
      return new Response(JSON.stringify({ detail: `cell not reachable at ${cell}: ${String(e)}` }), {
        status: 502,
        headers: { "content-type": "application/json" },
      });
    }
  }
  const rel = staticPath(u.pathname, (r) => {
    const p = join(OUT, r);
    return existsSync(p) && statSync(p).isFile();
  });
  if (!rel) return new Response("not found", { status: 404 });
  const body = readFileSync(join(OUT, rel));
  const headers: Record<string, string> = { "content-type": contentType(rel), "x-content-type-options": "nosniff" };
  if (rel.endsWith(".html")) headers["content-security-policy"] = contentSecurityPolicy(scriptHashes, cell);
  return new Response(body, { status: 200, headers });
}

async function probe(origin: string, ms = 800): Promise<boolean> {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await net.fetch(`${origin}/api/v1/health`, { signal: ctl.signal });
    return r.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(t);
  }
}

/** Candidates: the configured cell, the USB-C link's fixed link-local address (SW-ORC Q2) and the mDNS name. */
const CANDIDATES = ["http://169.254.42.1:8000", "http://mcore-cell.local:8000", "http://localhost:8000"];

function registerIpc(win: BrowserWindow): void {
  ipcMain.handle("cell:get", () => cell);
  ipcMain.handle("cell:set", (_e, url: unknown) => {
    if (typeof url !== "string") throw new Error("cell address must be a string");
    cell = normalizeCell(url);
    try {
      writeFileSync(CONFIG(), JSON.stringify({ cell }));
    } catch {
      /* read-only profile */
    }
  });
  ipcMain.handle("cell:discover", async () => {
    const list = [...new Set([cell, ...CANDIDATES])];
    const ok = await Promise.all(list.map((c) => probe(c)));
    return list.filter((_, i) => ok[i]);
  });
  ipcMain.handle("file:saveText", async (_e, name: unknown, text: unknown) => {
    if (typeof name !== "string" || typeof text !== "string" || text.length > 16 * 1024 * 1024) throw new Error("bad save request");
    const safe = name.replace(/[^A-Za-z0-9_.-]/g, "_");
    if (E2E_DIR) {
      mkdirSync(E2E_DIR, { recursive: true });
      writeFileSync(join(E2E_DIR, safe), text);
      return true;
    }
    const r = await dialog.showSaveDialog(win, { defaultPath: safe });
    if (r.canceled || !r.filePath) return false;
    writeFileSync(r.filePath, text);
    return true;
  });
  ipcMain.handle("file:printPdf", async (_e, name: unknown, html: unknown) => {
    if (typeof name !== "string" || typeof html !== "string") throw new Error("bad print request");
    const w = new BrowserWindow({ show: false, webPreferences: { javascript: false, sandbox: true, contextIsolation: true } });
    await w.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(html)}`);
    const pdf = await w.webContents.printToPDF({ pageSize: "A4", printBackground: true });
    w.destroy();
    const safe = name.replace(/[^A-Za-z0-9_.-]/g, "_");
    if (E2E_DIR) {
      mkdirSync(E2E_DIR, { recursive: true });
      writeFileSync(join(E2E_DIR, safe), pdf);
      return true;
    }
    const r = await dialog.showSaveDialog(win, { defaultPath: safe, filters: [{ name: "PDF", extensions: ["pdf"] }] });
    if (r.canceled || !r.filePath) return false;
    writeFileSync(r.filePath, pdf);
    return true;
  });
}

async function createWindow(): Promise<void> {
  const win = new BrowserWindow({
    width: Number(process.env.MCORE_WIN_W ?? 1600),
    height: Number(process.env.MCORE_WIN_H ?? 960),
    title: "MCore Cell",
    show: process.env.MCORE_HIDDEN !== "1",
    webPreferences: {
      preload: join(__dirname, "preload.cjs"),
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
      webSecurity: true,
      spellcheck: false,
    },
  });
  win.webContents.on("will-navigate", (e, url) => {
    if (!navigationAllowed(url)) e.preventDefault();
  });
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  registerIpc(win);
  await win.loadURL(`${APP_ORIGIN}/`);
}

app.on("web-contents-created", (_e, contents) => {
  contents.on("will-attach-webview", (e) => e.preventDefault());
});

void app.whenReady().then(async () => {
  loadConfig();
  loadHashes();
  session.defaultSession.setPermissionRequestHandler((_wc, _perm, cb) => cb(false));
  protocol.handle(APP_SCHEME, handle);
  await createWindow();
});

app.on("window-all-closed", () => app.quit());
