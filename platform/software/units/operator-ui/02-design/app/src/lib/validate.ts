// In-app validation against the SW-ORC published JSON Schemas (SW-UI-R11, R23). It gives the operator fast feedback
// with the field path; SW-ORC validates everything again and stays authoritative (SW-ORC-R35).
import Ajv2020, { type ErrorObject, type ValidateFunction } from "ajv/dist/2020";
import type { ActionInfo, FieldError, SequenceStep } from "@/types/api";

export const MAX_UPLOAD_BYTES = 1 << 20; // 1 MiB, SW-ORC-R35
export const UPLOAD_EXTENSIONS = [".json", ".msl", ".yaml", ".yml"] as const;
export type UploadKind = "json" | "script" | "yaml";

/** `/steps/3/args/station` -> `$.steps[3].args.station` (the SW-ORC path format). */
export function pointerToPath(pointer: string, prefix = "$"): string {
  if (!pointer) return prefix;
  return (
    prefix +
    pointer
      .split("/")
      .slice(1)
      .map((p) => p.replace(/~1/g, "/").replace(/~0/g, "~"))
      .map((p) => (/^\d+$/.test(p) ? `[${p}]` : `.${p}`))
      .join("")
  );
}

export function ajvErrors(errors: ErrorObject[] | null | undefined, prefix = "$"): FieldError[] {
  return (errors ?? []).map((e) => {
    let path = pointerToPath(e.instancePath, prefix);
    let reason = e.message ?? "invalid";
    if (e.keyword === "additionalProperties" && typeof e.params.additionalProperty === "string") {
      path = `${path}.${e.params.additionalProperty}`;
      reason = "is not allowed here";
    } else if (e.keyword === "required" && typeof e.params.missingProperty === "string") {
      path = `${path}.${e.params.missingProperty}`;
      reason = "is required";
    } else if (e.keyword === "enum" && Array.isArray(e.params.allowedValues)) {
      reason = `must be one of ${e.params.allowedValues.map(String).join(", ")}`;
    }
    return { path, reason };
  });
}

export class SchemaValidator {
  private readonly ajv = new Ajv2020({ allErrors: true, strict: false });
  private readonly docs = new Map<string, ValidateFunction>();
  private readonly actions = new Map<string, { info: ActionInfo; validate: ValidateFunction }>();

  addDocumentSchema(name: string, schema: Record<string, unknown>): void {
    const s = { ...schema };
    delete s.$id; // the same schema may be registered again after a reconnect
    this.docs.set(name, this.ajv.compile(s));
  }

  setActions(list: ActionInfo[]): void {
    this.actions.clear();
    for (const a of list) this.actions.set(a.name, { info: a, validate: this.ajv.compile(a.schema) });
  }

  hasDocument(name: string): boolean {
    return this.docs.has(name);
  }

  actionNames(): string[] {
    return [...this.actions.keys()].sort();
  }

  action(name: string): ActionInfo | undefined {
    return this.actions.get(name)?.info;
  }

  validateDocument(name: string, data: unknown): FieldError[] {
    const v = this.docs.get(name);
    if (!v) return [{ path: "$", reason: `schema '${name}' not loaded from the cell` }];
    return v(data) ? [] : ajvErrors(v.errors);
  }

  validateArgs(action: string, args: unknown, prefix = "$.args"): FieldError[] {
    const a = this.actions.get(action);
    if (!a) return [{ path: prefix.replace(/\.args$/, ".action"), reason: `unknown action '${action}'` }];
    return a.validate(args ?? {}) ? [] : ajvErrors(a.validate.errors, prefix);
  }

  /** The sequence schema, then every step's args against its action's schema (as SW-ORC does). */
  validateSequence(doc: unknown): FieldError[] {
    const errs = this.validateDocument("sequence", doc);
    if (errs.length) return errs;
    const steps = (doc as { steps: SequenceStep[] }).steps;
    return steps.flatMap((s, i) => this.validateArgs(s.action, s.args ?? {}, `$.steps[${i}].args`));
  }
}

export function extensionOf(name: string): string {
  const i = name.lastIndexOf(".");
  return i < 0 ? "" : name.slice(i).toLowerCase();
}

/** Type, size and content checks before anything parses a file (SW-UI-R23). */
export function checkUpload(name: string, bytes: Uint8Array): { ok: true; text: string; kind: UploadKind } | { ok: false; errors: FieldError[] } {
  const ext = extensionOf(name);
  if (!(UPLOAD_EXTENSIONS as readonly string[]).includes(ext))
    return { ok: false, errors: [{ path: "file", reason: `type '${ext || "?"}' not allowed (${UPLOAD_EXTENSIONS.join(" ")})` }] };
  if (bytes.byteLength > MAX_UPLOAD_BYTES) return { ok: false, errors: [{ path: "file", reason: "file larger than 1 MiB" }] };
  let text: string;
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return { ok: false, errors: [{ path: "file", reason: "not UTF-8 text" }] };
  }
  if (text.includes("\u0000")) return { ok: false, errors: [{ path: "file", reason: "contains NUL bytes" }] };
  const kind: UploadKind = ext === ".json" ? "json" : ext === ".msl" ? "script" : "yaml";
  return { ok: true, text, kind };
}

/** JSON as data only (no eval); syntax errors with line and column. */
export function parseJson(text: string): { ok: true; data: unknown } | { ok: false; errors: FieldError[] } {
  try {
    return { ok: true, data: JSON.parse(text) as unknown };
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    const m = /position (\d+)/.exec(msg);
    let where = "$";
    if (m?.[1]) {
      const pos = Number(m[1]);
      const before = text.slice(0, pos);
      const line = before.split("\n").length;
      where = `line ${line}`;
    }
    return { ok: false, errors: [{ path: where, reason: msg }] };
  }
}
