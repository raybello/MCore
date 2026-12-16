// After `next build` (static export): hash every inline <script> of the exported pages so the Electron shell can send
// a Content-Security-Policy without 'unsafe-inline' for scripts (SW-UI-R24). Output: out/csp.json.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { inlineScriptHashes } from "../electron/protocol.ts";

const OUT = resolve(dirname(fileURLToPath(import.meta.url)), "../out");

function htmlFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    return statSync(p).isDirectory() ? htmlFiles(p) : p.endsWith(".html") ? [p] : [];
  });
}

const hashes = new Set<string>();
for (const f of htmlFiles(OUT)) for (const h of inlineScriptHashes(readFileSync(f, "utf8"), (s) => createHash("sha256").update(s, "utf8").digest("base64"))) hashes.add(h);
writeFileSync(join(OUT, "csp.json"), JSON.stringify({ scriptHashes: [...hashes].sort() }, null, 1));
console.log(`csp.json: ${hashes.size} inline script hashes`);
