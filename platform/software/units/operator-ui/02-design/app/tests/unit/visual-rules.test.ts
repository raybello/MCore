// SW-UI-R10, R18: no emoji anywhere, no gradients, Lucide as the only icon set, TypeScript sources only.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

const ROOT = resolve(__dirname, "../..");
const DIRS = ["src", "electron", "e2e", "tests", "scripts"];

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    if (f === "node_modules" || f.startsWith(".")) return [];
    return statSync(p).isDirectory() ? files(p) : [p];
  });
}

const all = DIRS.flatMap((d) => files(join(ROOT, d)));
const EMOJI = /\p{Extended_Pictographic}/u;

describe("visual and source rules", () => {
  it("no emoji in any source, style or test file", () => {
    const bad = all.filter((f) => EMOJI.test(readFileSync(f, "utf8").replace(/[©®™]/g, "")));
    expect(bad).toEqual([]);
  });
  it("no gradient in any style or source", () => {
    const bad = all.filter((f) => !f.endsWith("visual-rules.test.ts") && !f.endsWith("misc.test.ts") && /(linear|radial|conic)-gradient\(/i.test(readFileSync(f, "utf8")));
    expect(bad).toEqual([]);
  });
  it("Lucide is the only icon library", () => {
    const icons = all.filter((f) => /from "(react-icons|@heroicons|@mui\/icons|@fortawesome|@tabler\/icons|@phosphor)/.test(readFileSync(f, "utf8")));
    expect(icons).toEqual([]);
    expect(all.some((f) => readFileSync(f, "utf8").includes('from "lucide-react"'))).toBe(true);
  });
  it("sources are TypeScript (no hand-written .js / .jsx)", () => {
    const js = all.filter((f) => /\.(m|c)?jsx?$/.test(f));
    expect(js).toEqual([]);
  });
});
