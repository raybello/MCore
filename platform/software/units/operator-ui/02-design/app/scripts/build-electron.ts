// Bundle the Electron main and preload (TypeScript) to CommonJS in dist-electron/ (SW-UI-R18, R33).
import { build } from "esbuild";

await build({
  entryPoints: { main: "electron/main.ts", preload: "electron/preload.ts" },
  outdir: "dist-electron",
  outExtension: { ".js": ".cjs" },
  bundle: true,
  platform: "node",
  format: "cjs",
  target: "node22",
  external: ["electron"],
  sourcemap: false,
  logLevel: "info",
});
