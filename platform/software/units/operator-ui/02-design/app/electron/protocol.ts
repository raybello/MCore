// Pure helpers of the Electron shell (SW-UI-R24, R33), unit tested: static file resolution for the app:// protocol
// (no path traversal), content types, the API proxy target, the Content-Security-Policy and the navigation rule.

export const APP_SCHEME = "app";
export const APP_HOST = "mcore";
export const APP_ORIGIN = `${APP_SCHEME}://${APP_HOST}`;

const TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".txt": "text/plain; charset=utf-8",
  ".map": "application/json",
  ".glb": "model/gltf-binary",
};

export function contentType(path: string): string {
  const i = path.lastIndexOf(".");
  return (i >= 0 && TYPES[path.slice(i).toLowerCase()]) || "application/octet-stream";
}

/**
 * Map an app:// URL path to a file inside the export root. Returns null for anything that would leave the root.
 * "/" -> "index.html"; "/x" -> "x.html" when Next exported a page without trailing slash.
 */
export function staticPath(urlPath: string, exists: (rel: string) => boolean): string | null {
  let p: string;
  try {
    p = decodeURIComponent(urlPath.split("?")[0]!.split("#")[0]!);
  } catch {
    return null;
  }
  if (p.includes("\0") || p.includes("\\")) return null;
  const parts = p.split("/").filter((s) => s !== "" && s !== ".");
  if (parts.some((s) => s === "..")) return null;
  const rel = parts.join("/");
  if (rel === "") return "index.html";
  if (exists(rel)) return rel;
  if (exists(`${rel}.html`)) return `${rel}.html`;
  if (exists(`${rel}/index.html`)) return `${rel}/index.html`;
  return null;
}

export function isApiPath(urlPath: string): boolean {
  return urlPath === "/api/v1" || urlPath.startsWith("/api/v1/");
}

/** app://mcore/api/v1/x?y -> http://cell:8000/api/v1/x?y (the connected cell only). */
export function proxyTarget(appUrl: string, cellOrigin: string): string {
  const u = new URL(appUrl);
  const c = new URL(cellOrigin);
  if (c.protocol !== "http:" && c.protocol !== "https:") throw new Error("cell address must be http(s)");
  return `${c.origin}${u.pathname}${u.search}`;
}

export function normalizeCell(input: string): string {
  const s = input.trim();
  const u = new URL(/^[a-z]+:\/\//i.test(s) ? s : `http://${s}`);
  if (u.protocol !== "http:" && u.protocol !== "https:") throw new Error("cell address must be http(s)");
  return u.origin;
}

/** CSP for the renderer: scripts only from the app and the hashed inline bootstrap; connections only to the cell. */
export function contentSecurityPolicy(scriptHashes: string[], cellOrigin: string): string {
  const c = new URL(cellOrigin);
  const ws = `${c.protocol === "https:" ? "wss:" : "ws:"}//${c.host}`;
  const hashes = scriptHashes.map((h) => `'sha256-${h}'`).join(" ");
  return [
    "default-src 'self'",
    `script-src 'self' ${hashes} 'unsafe-eval'`.replace(/\s+/g, " "),
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' blob: data:",
    "font-src 'self'",
    `connect-src 'self' ${c.origin} ${ws}`,
    "frame-src 'self' about:",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
  ].join("; ");
}

/** Navigation stays on the app origin; everything else is refused (SW-UI-R24). */
export function navigationAllowed(url: string): boolean {
  try {
    const u = new URL(url);
    return u.protocol === `${APP_SCHEME}:` && u.host === APP_HOST;
  } catch {
    return false;
  }
}

/** sha256 (base64) of every inline <script> body in an HTML document. */
export function inlineScriptHashes(html: string, sha256b64: (s: string) => string): string[] {
  const out: string[] = [];
  const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html)) !== null) {
    const attrs = m[1] ?? "";
    const body = m[2] ?? "";
    if (/\bsrc\s*=/.test(attrs) || body.length === 0) continue;
    out.push(sha256b64(body));
  }
  return out;
}
