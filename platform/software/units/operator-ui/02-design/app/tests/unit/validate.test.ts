// Every input validator (SW-UI-R11, R14, R23), against the real SW-ORC schemas from the repository.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { SchemaValidator, ajvErrors, checkUpload, extensionOf, parseJson, pointerToPath, MAX_UPLOAD_BYTES } from "@/lib/validate";
import type { ActionInfo } from "@/types/api";

const SCHEMAS = resolve(__dirname, "../../../../../orchestrator/02-design/orc/mcore_orc/schemas");
const load = (n: string) => JSON.parse(readFileSync(resolve(SCHEMAS, `${n}.schema.json`), "utf8")) as Record<string, unknown>;

// the real SW-ORC action catalogue the validators were precompiled from (scripts/gen-validators.ts)
const ACTIONS = JSON.parse(readFileSync(resolve(__dirname, "../../src/generated/actions.json"), "utf8")) as ActionInfo[];

function validator(): SchemaValidator {
  const v = new SchemaValidator();
  for (const n of ["sequence", "recipe", "graph"]) v.addDocumentSchema(n, load(n));
  v.setActions(ACTIONS);
  return v;
}

describe("pointerToPath", () => {
  it("formats like SW-ORC", () => {
    expect(pointerToPath("/steps/3/args/station")).toBe("$.steps[3].args.station");
    expect(pointerToPath("")).toBe("$");
    expect(pointerToPath("/a~1b/c~0d", "$.x")).toBe("$.x.a/b.c~d");
  });
});

describe("SchemaValidator", () => {
  const v = validator();
  it("accepts a valid sequence", () => {
    expect(v.validateSequence({ steps: [{ action: "transfer", args: { from: "WIO-CAS", to: "WIO-PAL", slot: 1 } }] })).toEqual([]);
  });
  it("names the field path of a bad enum value", () => {
    const e = v.validateSequence({ steps: [{ action: "transfer", args: { from: "NOWHERE", to: "WIO-PAL" } }] });
    expect(e[0]?.path).toBe("$.steps[0].args.from");
    expect(e[0]?.reason).toContain("must be one of");
  });
  it("reports missing and extra properties at their path", () => {
    const e = v.validateArgs("transfer", { from: "WIO-CAS", bogus: 1 });
    expect(e.map((x) => x.path).sort()).toEqual(["$.args.bogus", "$.args.to"]);
  });
  it("refuses unknown actions", () => {
    expect(v.validateArgs("fly", {})[0]).toEqual({ path: "$.action", reason: "unknown action 'fly'" });
  });
  it("checks the document schema before the actions", () => {
    const e = v.validateSequence({ steps: [], extra: true });
    expect(e.some((x) => x.path === "$.extra")).toBe(true);
    expect(e.some((x) => x.path === "$.steps")).toBe(true);
  });
  it("checks the joint vector length and range", () => {
    expect(v.validateArgs("move_joints", { q_deg: [0, 0, 0] })[0]?.path).toBe("$.args.q_deg");
    expect(v.validateArgs("move_joints", { q_deg: [0, 0, 0, 0, 0, 200] })[0]?.path).toBe("$.args.q_deg[5]");
  });
  it("validates graphs and recipes", () => {
    expect(v.validateDocument("graph", { nodes: [{ id: "start", type: "start" }], edges: [] })).toEqual([]);
    expect(v.validateDocument("graph", { nodes: [] , edges: []}).length).toBeGreaterThan(0);
    expect(v.validateDocument("recipe", { name: "x", version: "1.0", flow: [] }).length).toBeGreaterThan(0);
  });
  it("reports a schema that was not loaded", () => {
    expect(new SchemaValidator().validateDocument("sequence", {})[0]?.reason).toContain("not loaded");
  });
  it("lists the catalogue", () => {
    expect(v.actionNames()).toContain("move_joints");
    expect(v.actionNames()).toHaveLength(ACTIONS.length);
    expect(v.action("transfer")?.category).toBe("arm");
    expect(v.hasDocument("graph")).toBe(true);
  });
  it("a schema that differs from the precompiled one is drift: SW-ORC validates it, the app reports it", () => {
    const d = validator();
    d.addDocumentSchema("sequence", { ...load("sequence"), title: "changed on the cell" });
    const changed = ACTIONS.map((a) => (a.name === "transfer" ? { ...a, schema: { ...a.schema, required: ["from"] } } : a));
    d.setActions(changed);
    expect(d.drift()).toEqual(["action:transfer", "doc:sequence"]);
    expect(d.validateDocument("sequence", { nonsense: true })).toEqual([]);
    expect(d.validateArgs("transfer", { from: "NOWHERE" })).toEqual([]);
    expect(d.validateArgs("move_joints", { q_deg: [0] })[0]?.path).toBe("$.args.q_deg"); // unchanged ones still checked
    d.setActions(ACTIONS);
    d.addDocumentSchema("sequence", load("sequence"));
    expect(d.drift()).toEqual([]);
  });
  it("no runtime code generation in the app (PM review Q3)", () => {
    const src = readFileSync(resolve(__dirname, "../../src/lib/validate.ts"), "utf8");
    expect(src).not.toMatch(/from "ajv\/dist\/2020"|new Ajv|\.compile\(/);
  });
  it("can load the same schema twice (reconnect)", () => {
    v.addDocumentSchema("sequence", load("sequence"));
    expect(v.validateSequence({ steps: [{ action: "transfer", args: { from: "WIO-CAS", to: "CTS-SPN" } }] })).toEqual([]);
  });
});

describe("ajvErrors", () => {
  it("handles null and plain errors", () => {
    expect(ajvErrors(null)).toEqual([]);
    expect(ajvErrors([{ instancePath: "/x", keyword: "type", params: {}, schemaPath: "", message: "must be number" }])).toEqual([{ path: "$.x", reason: "must be number" }]);
  });
});

describe("checkUpload (SW-UI-R23)", () => {
  const enc = (s: string) => new TextEncoder().encode(s);
  it("allows the four types and maps their kind", () => {
    expect(checkUpload("a.json", enc("{}"))).toMatchObject({ ok: true, kind: "json" });
    expect(checkUpload("a.MSL", enc("park"))).toMatchObject({ ok: true, kind: "script" });
    expect(checkUpload("a.yml", enc("a: 1"))).toMatchObject({ ok: true, kind: "yaml" });
    expect(checkUpload("a.yaml", enc("a: 1"))).toMatchObject({ ok: true, kind: "yaml" });
  });
  it("refuses other types, big files, non UTF-8 and NUL", () => {
    expect(checkUpload("a.exe", enc("MZ"))).toMatchObject({ ok: false, errors: [{ path: "file" }] });
    expect(checkUpload("noext", enc("x"))).toMatchObject({ ok: false });
    expect(checkUpload("a.json", new Uint8Array(MAX_UPLOAD_BYTES + 1))).toMatchObject({ ok: false, errors: [{ reason: "file larger than 1 MiB" }] });
    expect(checkUpload("a.json", new Uint8Array([0xff, 0xfe, 0x00]))).toMatchObject({ ok: false, errors: [{ reason: "not UTF-8 text" }] });
    expect(checkUpload("a.json", enc("{}\u0000"))).toMatchObject({ ok: false, errors: [{ reason: "contains NUL bytes" }] });
  });
  it("extension helper", () => {
    expect(extensionOf("x.tar.GZ")).toBe(".gz");
    expect(extensionOf("x")).toBe("");
  });
});

describe("parseJson", () => {
  it("parses data and reports the line of a syntax error", () => {
    expect(parseJson('{"a": 1}')).toEqual({ ok: true, data: { a: 1 } });
    const r = parseJson('{\n "a": 1,\n}');
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.errors[0]?.path).toMatch(/^line \d|^\$$/);
  });
  it("never evaluates code", () => {
    const r = parseJson("(() => 1)()");
    expect(r.ok).toBe(false);
  });
});
