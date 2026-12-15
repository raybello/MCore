"""Sequence sources (SW-ORC-R35, R36): JSON step lists, MCore Sequence Language (MSL) scripts and node graphs
(React Flow export). All three compile to the same validated step list, which then goes through the dry run.

MSL is declarative and parsed here line by line; there is no `eval`, no Python, no shell, no imports. Grammar:

    # comment
    <action> [key=value ...]          value: number | true | false | identifier | "string" | [v, v, ...]
    repeat <n> {                      1 <= n <= 100, nesting <= 4
        ...
    }

Example:
    couple_tool tool=fork
    transfer from=WIO-CAS slot=1 to=WIO-PAL
    prealign
    repeat 2 {
        lid station=CTS-SPN position=open
        lid station=CTS-SPN position=close
    }
"""
from __future__ import annotations

import json
import re

import jsonschema

from .engine import SequenceError, validate_steps
from .recipes_lib import schema

MAX_STEPS = 10_000
MAX_REPEAT = 100
MAX_UPLOAD = 1 << 20  # 1 MiB (SW-ORC-R35)
TOKEN = re.compile(r'\s*(?:(?P<key>[a-z_][a-z0-9_]*)=)?(?P<val>"(?:[^"\\]|\\.)*"|\[[^\]]*\]|[^\s]+)')
IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]*$")
NUM = re.compile(r"^-?\d+(?:\.\d+)?$")


def _schema_errors(name: str, data, prefix: str = "$") -> list[dict]:
    v = jsonschema.Draft202012Validator(schema(name))
    return [{"path": prefix + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e.absolute_path),
             "reason": e.message} for e in v.iter_errors(data)]


def from_json(data) -> list[dict]:
    errs = _schema_errors("sequence", data)
    if errs:
        raise SequenceError(errs)
    return validate_steps(data["steps"])


def _value(tok: str, where: str):
    if tok.startswith('"'):
        return json.loads(tok)
    if tok.startswith("["):
        inner = tok[1:-1].strip()
        return [] if not inner else [_value(x.strip(), where) for x in inner.split(",")]
    if tok in ("true", "false"):
        return tok == "true"
    if NUM.match(tok):
        return float(tok) if "." in tok else int(tok)
    if IDENT.match(tok):
        return tok
    raise SequenceError([{"path": where, "reason": f"bad value '{tok}'"}])


def from_script(text: str) -> list[dict]:
    if len(text.encode()) > MAX_UPLOAD:
        raise SequenceError([{"path": "$", "reason": "script larger than 1 MiB"}])
    lines = text.splitlines()
    pos = 0

    def block(depth: int) -> list[dict]:
        nonlocal pos
        out: list[dict] = []
        while pos < len(lines):
            n = pos + 1
            raw = lines[pos].split("#", 1)[0].strip()
            pos += 1
            if not raw:
                continue
            if raw == "}":
                if depth == 0:
                    raise SequenceError([{"path": f"line {n}", "reason": "unmatched '}'"}])
                return out
            m = re.match(r"^repeat\s+(\d+)\s*\{$", raw)
            if m:
                k = int(m.group(1))
                if not 1 <= k <= MAX_REPEAT:
                    raise SequenceError([{"path": f"line {n}", "reason": f"repeat count must be 1..{MAX_REPEAT}"}])
                if depth >= 4:
                    raise SequenceError([{"path": f"line {n}", "reason": "repeat nesting deeper than 4"}])
                body = block(depth + 1)
                for _ in range(k):
                    out.extend(dict(s, args=dict(s["args"])) for s in body)
                    if len(out) > MAX_STEPS:
                        raise SequenceError([{"path": f"line {n}", "reason": f"more than {MAX_STEPS} steps"}])
                continue
            head, _, rest = raw.partition(" ")
            if not re.match(r"^[a-z_]{2,40}$", head):
                raise SequenceError([{"path": f"line {n}", "reason": f"'{head}' is not an action name"}])
            args = {}
            for t in TOKEN.finditer(rest):
                if not t.group(0).strip():
                    continue
                if not t.group("key"):
                    raise SequenceError([{"path": f"line {n}", "reason": f"expected key=value, got '{t.group(0).strip()}'"}])
                args[t.group("key")] = _value(t.group("val"), f"line {n}")
            out.append({"action": head, "args": args, "label": f"line {n}"})
        if depth > 0:
            raise SequenceError([{"path": "end", "reason": "missing '}'"}])
        return out

    steps = block(0)
    if not steps:
        raise SequenceError([{"path": "$", "reason": "empty script"}])
    for i, s in enumerate(steps):
        s["id"] = f"msl{i:04d}"
    return validate_steps(steps)


def from_graph(data) -> list[dict]:
    errs = _schema_errors("graph", data)
    if errs:
        raise SequenceError(errs)
    nodes = {n["id"]: n for n in data["nodes"]}
    starts = [n for n in data["nodes"] if n.get("type") == "start"]
    if len(starts) != 1:
        raise SequenceError([{"path": "$.nodes", "reason": f"exactly one start node required, found {len(starts)}"}])
    nxt: dict[str, str] = {}
    for i, e in enumerate(data["edges"]):
        if e["source"] not in nodes or e["target"] not in nodes:
            raise SequenceError([{"path": f"$.edges[{i}]", "reason": "edge to an unknown node"}])
        if e["source"] in nxt:
            raise SequenceError([{"path": f"$.edges[{i}]", "reason": f"node {e['source']} has two outgoing edges "
                                  "(no branches in rev 1)"}])
        nxt[e["source"]] = e["target"]
    order, seen, cur = [], set(), starts[0]["id"]
    while cur in nxt:
        cur = nxt[cur]
        if cur in seen:
            raise SequenceError([{"path": f"$.nodes[{cur}]", "reason": "cycle"}])
        seen.add(cur)
        order.append(nodes[cur])
    unreachable = set(nodes) - seen - {starts[0]["id"]}
    if unreachable:
        raise SequenceError([{"path": "$.nodes", "reason": f"nodes not connected to start: {sorted(unreachable)}"}])
    steps = []
    for n in order:
        d = n.get("data") or {}
        if "action" not in d:
            raise SequenceError([{"path": f"$.nodes[{n['id']}].data.action", "reason": "missing"}])
        steps.append({"id": re.sub(r"[^A-Za-z0-9_.-]", "_", n["id"])[:60], "action": d["action"],
                      "args": d.get("args", {}), "label": d.get("label", d["action"])})
    if not steps:
        raise SequenceError([{"path": "$", "reason": "graph has no steps after start"}])
    return validate_steps(steps)


ALLOWED_UPLOADS = {".json": "application/json", ".msl": "text/plain", ".yaml": "application/yaml",
                   ".yml": "application/yaml"}


def check_upload(filename: str, content: bytes) -> str:
    """Type (allow-list), size (≤ 1 MiB) and content (UTF-8 text, no NUL) before anything parses it (SW-ORC-R35)."""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_UPLOADS:
        raise SequenceError([{"path": "file", "reason": f"type '{ext or '?'}' not allowed ({sorted(ALLOWED_UPLOADS)})"}])
    if len(content) > MAX_UPLOAD:
        raise SequenceError([{"path": "file", "reason": "file larger than 1 MiB"}])
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as e:
        raise SequenceError([{"path": "file", "reason": "not UTF-8 text"}]) from e
    if "\x00" in text:
        raise SequenceError([{"path": "file", "reason": "binary content"}])
    return text


def compile_any(kind: str, payload) -> list[dict]:
    if kind == "json":
        return from_json(payload if not isinstance(payload, str) else json.loads(payload))
    if kind == "script":
        return from_script(payload)
    if kind == "graph":
        return from_graph(payload if not isinstance(payload, str) else json.loads(payload))
    raise SequenceError([{"path": "kind", "reason": f"unknown kind '{kind}' (json | script | graph)"}])
