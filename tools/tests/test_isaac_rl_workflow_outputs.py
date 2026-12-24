"""Fail if a generator in isaac-rl-visuals.yml reads an ``outputs/`` file that no earlier step writes.

``outputs/`` (isaac-rl, git-ignored) is empty on every CI run: the job cleans it at the end. A script that reads
``outputs/p3/parity_raw.json`` therefore needs an earlier call in the same job that writes it (run 51422076287 of
MCORE-266 stopped there). This test walks the workflow's script calls in order and, for each script, finds the
``outputs/...`` paths it reads and writes by static analysis (``ast``), without running anything (Isaac Sim, the GPU
and WSL are not on the CI runner):

* a path is a chain of ``/`` joins that contains the string ``"outputs"`` (through module-level names such as
  ``OUT = PKG / "outputs" / "p3"``, argparse defaults and ``twin_pack.DEFAULT_PACK_REL``);
* it is a **read** when it is opened (``.read_text()``, ``.read_bytes()``, ``json.loads``/``np.load``/``open`` of
  it, ``load_twin_pack()`` with its default pack), a **write** when it is written or created (``.write_text()``,
  ``.mkdir()``, ``.parent.mkdir()``, ``savefig``/``np.savez``), or for an argparse option whose use is not visible,
  by its name (``--out*``, ``--work`` write; anything else reads);
* a read is satisfied by a write of the same path or of a directory above it (not the bare ``outputs`` root), in an
  earlier call or in the same script (scripts that write and then read their own work files).

Heuristic, not a proof: a path built by string formatting or passed through a helper in another module is not seen.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "isaac-rl-visuals.yml"
RL_DIR = ROOT / "platform" / "software" / "units" / "orchestrator" / "04-build" / "src" / "isaac-rl"
TWIN_PACK_PY = RL_DIR / "mcore_isaac_rl" / "twin_pack.py"

# every form the workflow uses to start a generator: `& $env:PY scripts/x.py`, `& C:\...\python.exe scripts/x.py`,
# `wsl nice -n 10 ~/venvs/.../python scripts/x.py`
_CALL = re.compile(r"(?:^|[\s;])(?:&\s+\S+|wsl\s+(?:nice\s+-n\s+\d+\s+)?\S+)\s+scripts/(?P<script>[\w./-]+\.py)"
                   r"(?P<args>[^;\n]*)", re.M)

READ_ATTRS = {"read_text", "read_bytes", "open", "iterdir", "glob", "rglob"}
WRITE_ATTRS = {"write_text", "write_bytes", "mkdir", "touch"}
READ_FUNCS = {"loads", "load", "open", "read_csv", "imread", "Stage", "Open", "open_stage"}
WRITE_FUNCS = {"savefig", "savez", "savez_compressed", "save", "imwrite", "Export"}


def script_calls(workflow_text: str) -> list[tuple[str, str, list[str]]]:
    """[(step name, script, args)] in workflow order."""
    job = yaml.safe_load(workflow_text)["jobs"]["gpu"]
    calls = []
    for step in job.get("steps") or []:
        for m in _CALL.finditer(step.get("run", "")):
            calls.append((step.get("name", ""), m.group("script"), m.group("args").split("if (")[0].split()))
    return calls


def _default_pack_rel() -> str:
    m = re.search(r'DEFAULT_PACK_REL\s*=\s*"([^"]+)"', TWIN_PACK_PY.read_text(encoding="utf-8"))
    rel = m.group(1)
    return rel[rel.index("outputs/"):]


class _Paths(ast.NodeVisitor):
    """Collect (kind, outputs path) of one script."""

    def __init__(self, tree: ast.Module, call_args: list[str]):
        self.tree, self.call_args = tree, call_args
        self.names: dict[str, str] = {}      # module/function-level Name -> outputs path
        self.opts: dict[str, str] = {}       # argparse dest -> default outputs path
        self.found: list[tuple[str, str]] = []
        self.parent: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                self.parent[child] = node

    def path_of(self, node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return self.names.get(node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in ("args", "a"):
            return self.opts.get(node.attr)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("Path", "str") \
                and node.args:
            return self.path_of(node.args[0])
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            left = self.path_of(node.left)
            right = node.right.value if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str) \
                else None
            if left is not None:
                return f"{left}/{right}" if right else None
            if right == "outputs":
                return "outputs"
        return None

    def bind_names(self) -> None:
        for _ in range(3):                    # chains like OUT = PKG / "outputs"; RAW = OUT / "p3"
            for node in ast.walk(self.tree):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    p = self.path_of(node.value)
                    if p:
                        self.names[node.targets[0].id] = p

    def bind_options(self) -> None:
        for node in ast.walk(self.tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "add_argument" and node.args
                    and isinstance(node.args[0], ast.Constant) and str(node.args[0].value).startswith("--")):
                continue
            flag = node.args[0].value
            default = next((self.path_of(k.value) for k in node.keywords if k.arg == "default"), None)
            if default and flag not in self.call_args:      # an explicit value in the workflow is not an outputs default
                self.opts[flag[2:].replace("-", "_")] = default

    def classify(self, node: ast.AST) -> str | None:
        par = self.parent.get(node)
        if isinstance(par, ast.Attribute):
            if par.attr in READ_ATTRS or par.attr == "exists":
                return "read" if par.attr != "exists" else None
            if par.attr in WRITE_ATTRS:
                return "write"
            if par.attr == "parent":
                gp = self.parent.get(par)
                if isinstance(gp, ast.Attribute) and gp.attr == "mkdir":
                    return "write"
        if isinstance(par, ast.Call) and node in par.args:
            fn = par.func.attr if isinstance(par.func, ast.Attribute) else getattr(par.func, "id", "")
            if fn in WRITE_FUNCS:
                return "write"
            if fn in READ_FUNCS:
                return "read"
        if isinstance(par, ast.Call) and isinstance(par.func, ast.Name) and par.func.id in ("Path", "str"):
            return self.classify(par)
        return None

    def collect(self) -> list[tuple[str, str]]:
        self.bind_names()
        self.bind_options()
        seen_opts: dict[str, str] = {}
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "load_twin_pack" \
                    and not any(k.arg == "path" for k in node.keywords) and not node.args:
                self.found.append(("read", _default_pack_rel()))
            if isinstance(node, (ast.Name, ast.Attribute, ast.BinOp)):
                if isinstance(self.parent.get(node), ast.BinOp) and isinstance(node, ast.BinOp):
                    continue                  # only the outermost join
                p = self.path_of(node)
                if not p or (isinstance(node, ast.Name) and isinstance(self.parent.get(node), ast.Assign)):
                    continue
                kind = self.classify(node)
                if isinstance(node, ast.Attribute) and node.attr in self.opts:
                    if kind:
                        seen_opts[node.attr] = seen_opts.get(node.attr) or kind
                    continue
                if kind:
                    self.found.append((kind, p))
        for dest, path in self.opts.items():   # options: by use, else by name
            kind = seen_opts.get(dest) or ("write" if dest.startswith("out") or dest == "work" else "read")
            self.found.append((kind, path))
        return self.found


def script_paths(script: Path, call_args: list[str]) -> list[tuple[str, str]]:
    tree = ast.parse(script.read_text(encoding="utf-8"))
    return [(k, str(PurePosixPath(p))) for k, p in _Paths(tree, call_args).collect()]


def _covered(path: str, written: set[str]) -> bool:
    # a work directory at the outputs/ root (verify_p2b_cameras --work) says nothing about which files it holds
    return any(path == w or path.startswith(w + "/") for w in written if w != "outputs")


def unproduced_reads(workflow_text: str) -> list[str]:
    written: set[str] = set()
    problems = []
    for step, script, args in script_calls(workflow_text):
        paths = script_paths(RL_DIR / "scripts" / script, args)
        own = {p for k, p in paths if k == "write"}
        for kind, p in paths:
            if kind == "read" and not _covered(p, written | own):
                problems.append(f"{step}: scripts/{script} reads {p}, which no earlier step writes")
        written |= own
    return problems


def test_workflow_calls_are_found():
    calls = [s for _, s, _ in script_calls(WORKFLOW_PATH.read_text(encoding="utf-8"))]
    for s in ("export_isaac_usd.py", "export_twin_pack.py", "p3_parity_states.py", "render_p3_visuals.py",
              "render_p3_step0.py", "p4_render_all.py"):
        assert s in calls, f"{s} not found among the workflow's generator calls: {calls}"
    assert all((RL_DIR / "scripts" / s).exists() for s in calls), "the workflow calls a script that does not exist"


def test_every_outputs_read_has_an_earlier_producer():
    problems = unproduced_reads(WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert not problems, "Generators read outputs/ files no earlier step writes:\n" + "\n".join(problems)


def test_catches_the_missing_parity_producer():
    """The workflow of run 51422076287 (no parity step before render_p3_visuals.py) must fail this check."""
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    broken = "\n".join(line for line in text.splitlines()
                       if "p3_parity_states.py" not in line and "verify_p3_clearance.py" not in line)
    problems = unproduced_reads(broken)
    assert any("render_p3_visuals.py reads outputs/p3/parity_raw.json" in p for p in problems), problems


def test_catches_a_missing_usd_export():
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    broken = "\n".join(line for line in text.splitlines() if "export_isaac_usd.py" not in line)
    problems = unproduced_reads(broken)
    assert any("outputs/usd" in p for p in problems), problems
