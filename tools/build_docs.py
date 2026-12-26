#!/usr/bin/env python3
"""Assemble the MkDocs Material documentation tree (`build/mkdocs/`) from live repo sources.

Zero manual copy-paste drift: every station, unit, recipe, program spec, SW-ORC Python module,
SW-UI TypeScript module, and Plane-synced manual is assembled directly from its authoritative
source file in the repository, with relative links and images rewritten cleanly for
`mkdocs build --strict`.

Usage:
  python3 tools/build_docs.py                  # assemble build/mkdocs/ (runs TypeDoc for SW-UI)
  python3 tools/build_docs.py --skip-typedoc   # assemble without re-running pnpm typedoc
  python3 tools/build_docs.py --build          # assemble and run `mkdocs build --strict`
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "mkdocs"
TYPEDOC_OUT = ROOT / "build" / "typedoc" / "sw-ui"
GEN_VIS = ROOT / "docs" / "generated"
ORC_PKG = ROOT / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc" / "mcore_orc"
UI_APP = ROOT / "platform" / "software" / "units" / "operator-ui" / "02-design" / "app"
RECIPES_DIR = ORC_PKG / "recipes"
REPO_URL = "https://github.com/raybello/MCore"
PLANE_BASE = "https://plane.raybello.com/voltpak"
PLANE_PROJECT = "0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c"

STATION_ORDER = [
    ("precision-station", "Precision station", "stations/precision-station"),
    ("arm-station", "Arm station", "stations/arm-station"),
    ("wafer-io-station", "Wafer I/O station", "stations/wafer-io-station"),
    ("coat-station", "Coat station", "stations/coat-station"),
    ("wet-station", "Wet station", "stations/wet-station"),
    ("cure-station", "Cure station", "stations/cure-station"),
    ("feeder-station", "Feeder station", "stations/feeder-station"),
]

PLATFORM_ORDER = [
    ("frame-enclosure", "Frame & enclosure", "platform/frame-enclosure"),
    ("electronics", "Electronics", "platform/electronics"),
    ("firmware", "Firmware", "platform/firmware"),
    ("software", "Software", "platform/software"),
    ("process", "Process", "platform/process"),
    ("safety", "Safety", "platform/safety"),
]

STAGE_DOCS = [
    ("01-requirements/requirements.md", "requirements.md", "Requirements"),
    ("02-design/design.md", "design.md", "Design"),
    ("03-review/review.md", "review.md", "Review"),
    ("04-build/build-log.md", "build.md", "Build"),
    ("05-verification/test-plan.md", "verification.md", "Verification"),
]


def _read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _plane_item_link(plane_id: str) -> str:
    return f"[{plane_id}]({PLANE_BASE}/browse/{plane_id}/)"


def _plane_page_url(page_id: str) -> str:
    return f"{PLANE_BASE}/projects/{PLANE_PROJECT}/pages/{page_id}"


def _rel_link(from_doc: str, to_doc: str) -> str:
    """Compute POSIX relative link from one doc path (inside build/mkdocs) to another."""
    from_dir = Path(from_doc).parent
    rel = os.path.relpath(Path(to_doc), from_dir)
    return Path(rel).as_posix()


def _copy_asset(src: Path) -> str | None:
    """Copy a repo image/asset into build/mkdocs/assets/repo/<rel> and return its doc-relative path."""
    try:
        rel = src.resolve().relative_to(ROOT.resolve())
    except ValueError:
        return None
    if not src.is_file():
        return None
    vector = Path("diagrams") / rel.with_suffix(".svg")
    if src.suffix == ".png" and (GEN_VIS / vector).is_file():
        return (Path("assets/generated") / vector).as_posix()
    doc_path = Path("assets") / "repo" / rel
    dst = OUT / doc_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        shutil.copy2(src, dst)
    return doc_path.as_posix()


def _is_nonempty_stage_doc(path: Path) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) < 40:
        return False
    return True


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:]
    return text


INLINE_OR_LINK_RE = re.compile(
    r"(?P<bang>!?)\[(?P<text>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<href>[^)\s]+)(?P<title>\s+\"[^\"]*\")?\)"
    r"|(?P<code>`[^`]+`)"
)


def rewrite_markdown(
    text: str,
    src_file: Path,
    dst_doc: str,
    repo_to_doc: dict[Path, str],
) -> str:
    """Rewrite relative links and images in markdown so `mkdocs build --strict` has zero broken links."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    in_fence = False
    fence_char = ""

    def repl(m: re.Match) -> str:
        if m.group("code"):
            return m.group(0)
        bang = m.group("bang")
        label = m.group("text")
        href = m.group("href")
        title = m.group("title") or ""

        if re.match(r"^(https?://|mailto:|tel:|data:)", href) or href.startswith("#"):
            return m.group(0)

        path_part, _, frag = href.partition("#")
        if not path_part:
            return m.group(0)

        resolved = (src_file.parent / path_part).resolve()
        try:
            rel_repo = resolved.relative_to(ROOT.resolve())
        except ValueError:
            return f"`{label}`" if not bang else ""

        if bang:
            asset = _copy_asset(resolved)
            if asset:
                return f"![{label}]({_rel_link(dst_doc, asset)}{title})"
            return f"*[image missing: `{rel_repo.as_posix()}`]*"

        # Link to another doc page included in this MkDocs site
        if resolved in repo_to_doc:
            target_doc = repo_to_doc[resolved]
            link = _rel_link(dst_doc, target_doc)
            return f"[{label}]({link}{title})"

        # Link to another repo file or directory -> GitHub URL
        if resolved.exists():
            kind = "tree" if resolved.is_dir() else "blob"
            url = f"{REPO_URL}/{kind}/main/{rel_repo.as_posix()}"
            if frag:
                url += f"#{frag}"
            return f"[{label}]({url}{title})"

        # Missing relative target -> degrade gracefully to inline code (no broken link in strict mode)
        return f"`{label}`"

    for line in lines:
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            ch = st[:3]
            if not in_fence:
                in_fence = True
                fence_char = ch
                mermaid = st[3:].strip() == "mermaid"
            elif st.startswith(fence_char):
                in_fence = False
            out.append(line)
            continue
        if in_fence:
            if mermaid:
                # A second colon breaks Mermaid's one-line state note syntax.
                line = re.sub(r"^( +)(note (?:left|right) of \w+) *: *(.+:.+)$",
                              r"\1\2\n\1    \3\n\1end note", line)
            out.append(line)
            continue
        out.append(INLINE_OR_LINK_RE.sub(repl, line))
    return "".join(out)


def write_doc(doc_path: str, content: str) -> None:
    dst = OUT / doc_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(content, encoding="utf-8")


def copy_and_rewrite(src: Path, dst_doc: str, repo_to_doc: dict[Path, str], header: str = "") -> None:
    raw = _strip_frontmatter(src.read_text(encoding="utf-8", errors="replace"))
    rewritten = rewrite_markdown(raw, src, dst_doc, repo_to_doc)
    write_doc(dst_doc, rewritten + ("\n\n" + header + "\n" if header else ""))


def _bom_markdown(bom_path: Path) -> str:
    if not bom_path.is_file():
        return ""
    with bom_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return ""
    lines = [
        "## Bill of Materials",
        "",
        "| Part ID | Description | Qty | Route | Material | Unit Cost (USD) |",
        "|---|---|---:|---|---|---:|",
    ]
    total = 0.0
    for r in rows[:60]:
        pid = r.get("part_id", "")
        desc = (r.get("description") or r.get("name") or "").replace("|", "\\|")
        qty = r.get("qty", "1")
        route = r.get("fab_route", "")
        mat = (r.get("material") or "").replace("|", "\\|")
        cost = r.get("unit_cost_usd", "")
        try:
            total += float(qty or 1) * float(cost or 0)
        except ValueError:
            pass
        lines.append(f"| `{pid}` | {desc} | {qty} | `{route}` | {mat} | {cost} |")
    if len(rows) > 60:
        lines.append(f"| … | *({len(rows) - 60} more rows in `bom.csv`)* | | | | |")
    if total > 0:
        lines.append("")
        lines.append(f"**BOM roll-up estimate:** `${total:,.2f}` USD (source: `{bom_path.relative_to(ROOT).as_posix()}`).")
    return "\n".join(lines)


def _run_typedoc() -> bool:
    if not (UI_APP / "node_modules" / ".bin" / "typedoc").exists():
        print("WARN: SW-UI typedoc not installed in node_modules; skipping TypeDoc generation.", flush=True)
        return False
    if TYPEDOC_OUT.exists():
        shutil.rmtree(TYPEDOC_OUT)
    TYPEDOC_OUT.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        ["pnpm", "--dir", str(UI_APP), "run", "docs"],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        print("WARN: TypeDoc exited non-zero:\n", res.stdout, res.stderr, flush=True)
        return False
    print("TypeDoc generated SW-UI TypeScript reference.", flush=True)
    return True


def _discover_orc_modules() -> list[tuple[str, str, Path]]:
    """Return sorted (dotted_module, doc_rel_path, py_file) for mcore_orc."""
    mods: list[tuple[str, str, Path]] = []
    for py in sorted(ORC_PKG.rglob("*.py")):
        if py.name == "__init__.py" or "__pycache__" in py.parts:
            continue
        rel = py.relative_to(ORC_PKG).with_suffix("")
        dotted = "mcore_orc." + ".".join(rel.parts)
        doc_path = "reference/sw-orc/" + "/".join(rel.parts) + ".md"
        mods.append((dotted, doc_path, py))
    return mods


def _build_recipe_mermaid(rec: dict) -> str:
    flow = rec.get("flow") or []
    lines = ["```mermaid", "flowchart TD"]
    prev = None
    for idx, step in enumerate(flow):
        sid = f"S{idx}"
        act = step.get("action", "step")
        args = step.get("args") or {}
        if act == "transfer":
            label = f"{step.get('id', act)}: {args.get('from', '?')} -> {args.get('to', '?')}"
        elif act == "dock_tool":
            label = f"dock {args.get('tool', '')}"
        else:
            label = f"{step.get('id', act)} ({act})"
        safe = label.replace('"', "'")
        lines.append(f'    {sid}["{safe}"]')
        if prev is not None:
            lines.append(f"    {prev} --> {sid}")
        prev = sid
    lines.append("```")
    return "\n".join(lines)


EXPECTED_TOP_NAV = [
    "Home",
    "Stations & Units",
    "Recipes",
    "Software",
    "Simulation and RL",
    "Operations",
    "Program",
    "Reference",
]

_SUMMARY_BULLET_RE = re.compile(r"^(?P<indent> *)\* (?:\[(?P<label>[^\]]+)\]\((?P<href>[^)]+)\)|(?P<heading>.+))$")


def validate_summary(summary_lines: list[str]) -> None:
    """Validate SUMMARY.md structure for mkdocs-literate-nav (4-space nesting, 8 top-level tabs, single Home)."""
    top_level: list[str] = []
    home_links = 0
    index_md_refs = 0

    for lineno, line in enumerate(summary_lines, 1):
        if not line.strip():
            continue
        m = _SUMMARY_BULLET_RE.match(line)
        if not m:
            raise ValueError(f"SUMMARY.md line {lineno}: invalid nav bullet: {line!r}")
        indent = len(m.group("indent"))
        if indent % 4 != 0:
            raise ValueError(
                f"SUMMARY.md line {lineno}: indentation must be a multiple of 4 spaces for Python-Markdown "
                f"(got {indent} spaces): {line!r}"
            )
        label = (m.group("label") or m.group("heading") or "").strip()
        href = (m.group("href") or "").strip()
        if indent == 0:
            top_level.append(label)
        if label == "Home":
            home_links += 1
        if href == "index.md":
            index_md_refs += 1

    if top_level != EXPECTED_TOP_NAV:
        raise ValueError(f"SUMMARY.md top-level nav mismatch: got {top_level!r}, expected {EXPECTED_TOP_NAV!r}")
    if home_links != 1:
        raise ValueError(f"SUMMARY.md must contain exactly 1 'Home' entry, found {home_links}")
    if index_md_refs != 1:
        raise ValueError(f"SUMMARY.md must reference 'index.md' exactly once, found {index_md_refs}")


def cards(*items: tuple[str, str, str]) -> str:
    links = [f"- **[{title}]({url})**\n\n    {body}" for title, url, body in items]
    return '<div class="grid cards" markdown>\n\n' + "\n\n".join(links) + "\n\n</div>\n\n"


def station_map(units, unit_meta):
    """Keep the map and linked stage lists on the same registry snapshot."""
    diagram = ["```mermaid", "flowchart LR"]
    sections = []
    for index, (slug, title, folder) in enumerate(STATION_ORDER):
        members = [u for u in units if u["path"].startswith(folder + "/units/")]
        rows = []
        stages = {}
        for unit in members:
            uid = unit["id"]
            stage = unit_meta[uid]["stage"]
            stages[stage] = stages.get(stage, 0) + 1
            rows.append(f"| [{uid}](stations/{slug}/{uid}/index.md) | {unit['name']} | {stage} | {unit['gate']} |")
        label = "<br/>".join(f"{count} in {stage}" for stage, count in sorted(stages.items()))
        diagram.append(f'    S{index}["{title}"] --> U{index}["{label}"]')
        sections.append(f"## [{title}](stations/{slug}/index.md)\n\n"
                        "| Unit | Function | Stage | Gate |\n|---|---|---|---|\n" + "\n".join(rows))
    diagram.append("```")
    return ("# Station and unit map\n\n"
            "Find the assembly that owns a function, then open the unit to inspect its stage evidence. "
            "Station membership comes from `00-program/units.yaml`. Stage comes from each unit’s `unit.yaml`. "
            "The gate column gives the target milestone. For shared systems, see [platform groups](index.md).\n\n"
            + "\n".join(diagram) + "\n\n" + "\n\n".join(sections) + "\n")


def milestone_page():
    """Join the binding plan criteria with live gate records in calendar order."""
    plan = (ROOT / "plan.md").read_text()
    calendar, gates = plan.split("### 10.2 Gates", 1)
    sprints = dict(re.findall(r"^\| (S\d+) .*?\*\*(M[0-9V])\*\* \|$", calendar, re.M))
    milestones = re.findall(r"^\*\*(M[0-9V]) — (.*?) \(.*?\n(.*?)(?=\n\n)", gates, re.M | re.S)
    if [key for key, _, _ in milestones] != list(sprints.values()) or not milestones:
        raise ValueError("Check plan.md sections 10.1 and 10.2 for inconsistent milestones")
    diagram = ["```mermaid", "flowchart TD"]
    sections = []
    for sprint, (key, title, block) in zip(sprints, milestones):
        record = (ROOT / "00-program/gates" / f"{key}.md").read_text()
        info = yaml.safe_load(record.split("---", 2)[1])
        criteria = next(line for line in block.splitlines() if line.startswith(("Deliverables:", "Exit criteria:")))
        diagram.append(f'    {key}["{key} · {title}"]')
        sections.append(f"## {key} · {title}\n\n"
                        f"{sprint} · Due {info['date']} · [Gate record · {info['status']}](gates/{key}.md)\n\n"
                        + criteria.split(": ", 1)[1].replace("Evidence:", "\n\n**Evidence** —"))
    diagram.extend(["    M0 --> M1 --> M2 --> M3 --> M4 --> M5 --> M6",
                    "    M2 -. Parallel design review .-> MV", "```"])
    return ("# Program phases and gates\n\n"
            "The baseline leads to precision and coupon tests, then integration, demonstration and release. "
            "MV checks the assembled design in parallel. It releases no unit. "
            "Dates and status come from the owner’s gate records. Criteria follow the "
            "[program plan, sections 10.1–10.3](https://github.com/raybello/MCore/blob/main/plan.md).\n\n"
            + "\n".join(diagram) + "\n\n" + "\n\n".join(sections) + "\n")


def check_walkthrough():
    expected = []
    for step in _read_yaml(RECIPES_DIR / "tv1.yaml")["flow"]:
        if step["action"] != "transfer":
            continue
        start, end = (step["args"][k] for k in ("from", "to"))
        if start == "@current":
            start = expected[-1][1][-1]
        if expected and start != expected[-1][1][-1]:
            raise ValueError(f"Discontinuous transfer at {step['id']}")
        if not expected or expected[-1][0] != step["segment"]:
            expected.append((step["segment"], [start]))
        expected[-1][1].append(end)
    text = (ROOT / "docs/meta/wafer.md").read_text()
    actual = [(name.lower().replace(" ", ""), route.split(" → "))
              for name, route in re.findall(r"^\d+\. \*\*(.+?)\.\*\* `([^`]+)`", text, re.M)]
    if actual != expected:
        raise ValueError(f"Update docs/meta/wafer.md routes: expected {expected}, got {actual}")


def build_site(skip_typedoc: bool = False) -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    units_reg = _read_yaml(ROOT / "00-program" / "units.yaml")
    placements = _read_yaml(ROOT / "00-program" / "layout" / "placements.yaml")
    sw_plane_cfg = _read_yaml(ROOT / "docs" / "software" / "plane-pages.yaml")
    manuals_cfg = _read_yaml(ROOT / "gtm" / "docs" / "plane-manuals.yaml")

    if __name__ == "__main__" and not __package__:
        from manual_status import status as sync_status
    else:
        from tools.manual_status import status as sync_status
    check_walkthrough()
    units = units_reg.get("units") or []
    unit_meta: dict[str, dict] = {}
    for u in units:
        uy = ROOT / u["path"] / "unit.yaml"
        meta = _read_yaml(uy) if uy.is_file() else {}
        unit_meta[u["id"]] = {**u, "stage": meta.get("stage", "program" if u["kind"] == "program" else "unknown")}

    # Pre-register repo_file -> doc_path mapping so cross-links resolve cleanly
    repo_to_doc: dict[Path, str] = {}
    for u in units:
        uid = u["id"]
        upath = u["path"]
        if upath.startswith("stations/"):
            slug = upath.split("/")[1]
            base = f"wiki/stations/{slug}/{uid}"
        elif upath.startswith("platform/"):
            slug = upath.split("/")[1]
            base = f"wiki/platform/{slug}/{uid}"
        else:
            continue
        for rel_src, dst_name, _ in STAGE_DOCS:
            p = (ROOT / upath / rel_src).resolve()
            if _is_nonempty_stage_doc(p):
                repo_to_doc[p] = f"{base}/{dst_name}"

    # Program docs mapping
    prog_single = [
        (ROOT / "00-program/requirements/system-requirements.md", "program/system-requirements.md"),
        (ROOT / "00-program/bom/cost-rollup.md", "program/bom/cost-rollup.md"),
        (ROOT / "00-program/bom/cost-allocations.md", "program/bom/cost-allocations.md"),
        (ROOT / "00-program/bom/carvera-rev1.md", "program/bom/carvera-rev1.md"),
        (ROOT / "00-program/risks.md", "program/risks.md"),
        (ROOT / "00-program/layout/cts-spn-study.md", "overview/cts-spn-study.md"),
    ]
    for src, dst in prog_single:
        if src.is_file():
            repo_to_doc[src.resolve()] = dst
    for p in sorted((ROOT / "00-program/interfaces").glob("ICD-*.md")):
        repo_to_doc[p.resolve()] = f"program/interfaces/{p.name}"
    for p in sorted((ROOT / "00-program/decisions").glob("ADR-[0-9]*.md")):
        repo_to_doc[p.resolve()] = f"program/decisions/{p.name}"
    for p in sorted((ROOT / "00-program/gates").glob("M*.md")):
        repo_to_doc[p.resolve()] = f"program/gates/{p.name}"

    # Manuals mapping
    for name in sw_plane_cfg.get("pages") or {}:
        src = (ROOT / "docs/software" / name).resolve()
        if src.is_file():
            repo_to_doc[src] = f"manuals/software/{name}"
    for key, entry in (manuals_cfg.get("pages") or {}).items():
        src = (ROOT / entry["source"]).resolve()
        if src.is_file():
            repo_to_doc[src] = f"manuals/{key}.md"

    # Simulation and RL framework mapping (docs/simulation/framework/*.md -> simulation/framework/*.md)
    sim_fw_dir = ROOT / "docs" / "simulation" / "framework"
    if sim_fw_dir.is_dir():
        for p in sorted(sim_fw_dir.glob("*.md")):
            repo_to_doc[p.resolve()] = f"simulation/framework/{p.name}"

    # Copy all auto-generated visuals into build/mkdocs/assets/generated/
    gen_dst = OUT / "assets" / "generated"
    if GEN_VIS.is_dir():
        shutil.copytree(GEN_VIS, gen_dst, dirs_exist_ok=True)
    cell_png = _copy_asset(ROOT / "docs/img/mcore-cell.png")

    # ------------------------------------------------------------------ 1. HOME & CELL LAYOUT
    status_rows = []
    for u in units:
        uid = u["id"]
        m = unit_meta[uid]
        plane = _plane_item_link(u["plane"])
        if u["path"].startswith("stations/"):
            slug = u["path"].split("/")[1]
            ulink = f"[`{uid}`](wiki/stations/{slug}/{uid}/index.md)"
        elif u["path"].startswith("platform/"):
            slug = u["path"].split("/")[1]
            ulink = f"[`{uid}`](wiki/platform/{slug}/{uid}/index.md)"
        else:
            ulink = f"`{uid}`"
        status_rows.append(f"| {ulink} | {u['name']} | `{u['kind']}` | **{m['stage']}** | `{u['gate']}` | {plane} |")

    home_md = f"""# From wafer to tested circuit

MCore is an open desktop cell for patterning metal traces, assembling components and probing the finished circuit. Explore the design or walk through a run in simulation.

<div class="grid cards" markdown>

- **[Run a simulation](meta/start.md)**

    Follow a wafer through the smoke recipe.

- **[Explore the cell](wiki/index.md)**

    Find a station, its parts and its review status.

- **[Trace a command](meta/architecture.md)**

    See how the console, twin and interlocks interact.

- **[Prepare a lab](manuals/index.md)**

    Review site requirements and safety procedures.

</div>

{f'![MCore cell with the transfer arm between process stations]({cell_png})' if cell_png else ''}

[Deck layout](overview/cell-layout.md) · [Program gates](program/index.md) · [API reference](reference/index.md) · [Contribute](meta/contributing.md)

## Live Unit Registry ({len(units)} Units)

<div id="registry-filter"></div>

| Unit | Name | Kind | Stage | Gate | Plane |
|---|---|---|---|---|---|
{chr(10).join(status_rows)}
"""
    write_doc("index.md", home_md)

    # Cell Layout overview page
    pl_rows = []
    for uid, entry in sorted((placements.get("units") or {}).items()):
        frame = entry.get("frame") or "bench"
        pos = entry.get("position") or "-"
        step = entry.get("step") or "default export / envelope"
        status = str(entry.get("status") or "").replace("|", "\\|")
        pl_rows.append(f"| `{uid}` | `{frame}` | `{pos}` | `{step}` | {status} |")

    layout_md = f"""# Cell Layout & Live Placements

All CAD renders, station overviews, recipe paths, and motion GIFs on this site are auto-generated directly from `00-program/layout/placements.yaml`, unit CAD `.step` exports, and `SW-ORC` kinematics.

## Deck Overview (Top & Isometric)

![Cell Deck Overview](../assets/generated/cell_deck_overview.png)

## Live Station Hand-Off Motion

=== "CTS-SPN Hand-off (Layout E)"
    ![CTS-SPN Hand-off](../assets/generated/handoffs/cts_spn_handoff.gif)

=== "PRS-CHK Hand-off"
    ![PRS-CHK Hand-off](../assets/generated/handoffs/prs_chk_handoff.gif)

## Unit Placements (`00-program/layout/placements.yaml`)

| Unit | Frame | Position (mm) | CAD Source | Status |
|---|---|---|---|---|
{chr(10).join(pl_rows)}
"""
    write_doc("overview/cell-layout.md", layout_md)
    if (ROOT / "00-program/layout/cts-spn-study.md").is_file():
        copy_and_rewrite(ROOT / "00-program/layout/cts-spn-study.md", "overview/cts-spn-study.md", repo_to_doc)

    # ------------------------------------------------------------------ 2. STATIONS & UNITS (COMPLETE WIKI)
    wiki_nav_lines: list[str] = []

    def build_group(kind_dir: str, group_list: list[tuple[str, str, str]], heading: str):
        wiki_nav_lines.append(f"    * {heading}")
        for slug, title, rel_root in group_list:
            group_units = [u for u in units if u["path"].startswith(f"{rel_root}/units/")]
            st_doc_dir = f"wiki/{kind_dir}/{slug}"
            st_index = f"{st_doc_dir}/index.md"
            st_img = f"assets/generated/stations/{slug}.png"
            st_img_block = f"![{title}]({_rel_link(st_index, st_img)})\n" if (OUT / st_img).is_file() else ""

            u_rows = []
            for u in group_units:
                uid = u["id"]
                st = unit_meta[uid]["stage"]
                u_rows.append(
                    f"| [`{uid}`]({uid}/index.md) | {u['name']} | **{st}** | `{u['gate']}` | {_plane_item_link(u['plane'])} |"
                )

            st_readme = ""
            sr_path = ROOT / rel_root / "README.md"
            if sr_path.is_file():
                st_readme = "\n" + rewrite_markdown(sr_path.read_text(encoding="utf-8"), sr_path, st_index, repo_to_doc)

            st_readme = re.sub(r"^# ", "## ", st_readme, flags=re.M)
            write_doc(
                st_index,
                f"# {title}\n\nSelect a unit to inspect its requirements, design and gate evidence.\n\n{st_img_block}\n## Units\n\n"
                "| Unit | Name | Stage | Gate | Plane |\n|---|---|---|---|---|\n"
                + "\n".join(u_rows)
                + f"\n{st_readme}\n",
            )
            wiki_nav_lines.append(f"        * [{title}]({st_index})")
            if slug == "coat-station" and (OUT / "overview/cts-spn-study.md").is_file():
                wiki_nav_lines.append("            * [CTS-SPN Layout E Study](overview/cts-spn-study.md)")

            for u in group_units:
                uid = u["id"]
                upath = ROOT / u["path"]
                udoc_dir = f"{st_doc_dir}/{uid}"
                u_index = f"{udoc_dir}/index.md"
                u_img = f"assets/generated/units/{uid}.png"
                u_img_block = (
                    f"\n## Auto-Generated CAD Views\n\n![{uid} CAD Views]({_rel_link(u_index, u_img)})\n"
                    if (OUT / u_img).is_file()
                    else ""
                )

                if uid == "FRM-STD":
                    u_img_block += f"\n[Stand cutting plan and assembly guide]({_rel_link(u_index, 'manuals/cell-stand-build-guide.md')})\n"
                if uid in {"FW-MOT", "FW-IO"}:
                    u_img_block = (
                        f"\n![Controller links and firmware owners]({_rel_link(u_index, 'assets/generated/controllers.svg')})\n\n"
                        f"[ICD-06 device protocols]({_rel_link(u_index, 'program/interfaces/ICD-06-device-protocols.md')})\n"
                    )
                stage_links = []
                stage_nav = []
                for rel_src, dst_name, slabel in STAGE_DOCS:
                    src = upath / rel_src
                    if _is_nonempty_stage_doc(src):
                        dst_doc = f"{udoc_dir}/{dst_name}"
                        copy_and_rewrite(
                            src, dst_doc, repo_to_doc,
                            header=f"!!! info \"Unit `{uid}` · {slabel}\"\n    Source: [`{u['path']}/{rel_src}`]({REPO_URL}/blob/main/{u['path']}/{rel_src}) · Plane: {_plane_item_link(u['plane'])}",
                        )
                        stage_links.append(f"- **[{slabel}]({dst_name})** (`{rel_src}`)")
                        stage_nav.append(f"                * [{slabel}]({dst_doc})")

                readme_body = ""
                if (upath / "README.md").is_file():
                    readme_body = "\n" + rewrite_markdown(
                        (upath / "README.md").read_text(encoding="utf-8"), upath / "README.md", u_index, repo_to_doc
                    )
                readme_body = re.sub(r"^# ", "## ", readme_body, flags=re.M)
                bom_md = _bom_markdown(upath / "02-design" / "bom.csv")

                write_doc(
                    u_index,
                    f"# {uid} — {u['name']}\n\n"
                    f"- **Stage:** `{unit_meta[uid]['stage']}` · **Gate:** `{u['gate']}` · **Kind:** `{u['kind']}`\n"
                    f"- **Plane:** {_plane_item_link(u['plane'])}\n"
                    f"- **Repository Folder:** [`{u['path']}`]({REPO_URL}/tree/main/{u['path']})\n"
                    f"{u_img_block}\n"
                    + ("## Stage Documents\n\n" + "\n".join(stage_links) + "\n" if stage_links else "")
                    + f"\n{readme_body}\n\n{bom_md}\n",
                )
                wiki_nav_lines.append(f"            * [{uid} · {u['name']}]({u_index})")
                wiki_nav_lines.extend(stage_nav)

    build_group("stations", STATION_ORDER, "Stations")
    build_group("platform", PLATFORM_ORDER, "Platform")

    wiki_index_rows = []
    for slug, title, _ in STATION_ORDER:
        wiki_index_rows.append(f"- **[{title}](stations/{slug}/index.md)**")
    plat_index_rows = []
    for slug, title, _ in PLATFORM_ORDER:
        plat_index_rows.append(f"- **[{title}](platform/{slug}/index.md)**")

    write_doc("wiki/map.md", station_map(units, unit_meta))
    write_doc(
        "wiki/index.md",
        "# Stations and units\n\n"
        "Every station, platform subsystem, and unit is assembled directly from `00-program/units.yaml` and the authoritative stage folders (`01-requirements` through `05-verification`).\n\n"
        + cards(("Station map", "map.md", "Find each unit, its stage and target gate."),
                ("Deck layout", "../overview/cell-layout.md", "Compare placements and handoffs."))
        + "## Stations\n\n" + "\n".join(wiki_index_rows) + "\n\n"
        "## Platform Subsystems\n\n" + "\n".join(plat_index_rows) + "\n",
    )

    # ------------------------------------------------------------------ 3. RECIPES & TEST VEHICLES
    recipe_nav_lines: list[str] = []
    recipe_table_rows: list[str] = []
    for rpath in sorted(RECIPES_DIR.glob("*.yaml")):
        rec = _read_yaml(rpath)
        rname = rec["name"]
        rtitle = rec.get("title", rname)
        rver = rec.get("version", "0.1.0")
        rstatus = rec.get("status", "draft")
        flow = rec.get("flow") or []
        rdoc = f"recipes/{rname}.md"
        path_img = f"assets/generated/recipes/{rname}_path.png"
        gif_img = f"assets/generated/recipes/{rname}_motion.gif"

        step_rows = []
        for idx, s in enumerate(flow, 1):
            args_str = ", ".join(f"`{k}={v}`" for k, v in (s.get("args") or {}).items()) or "—"
            step_rows.append(f"| {idx} | `{s.get('id', '')}` | `{s.get('segment', '-')}` | `{s.get('action', '')}` | {args_str} |")

        vis_block = ""
        if (OUT / path_img).is_file():
            vis_block += f"\n## Live Wafer & Tool Path\n\n![{rname} path]({_rel_link(rdoc, path_img)})\n"
        if (OUT / gif_img).is_file():
            vis_block += f"\n## Animated Cell Motion\n\n![{rname} motion]({_rel_link(rdoc, gif_img)})\n"

        rmd = f"""# Recipe: `{rname}`

**{rtitle}**

- **Version:** `{rver}` · **Status:** `{rstatus}` · **Steps:** `{len(flow)}`
- **Source:** [`{rpath.relative_to(ROOT).as_posix()}`]({REPO_URL}/blob/main/{rpath.relative_to(ROOT).as_posix()})
{vis_block}

## Process Flow Diagram

{_build_recipe_mermaid(rec)}

## Step Sequence

| # | Step ID | Segment | Action | Arguments |
|---:|---|---|---|---|
{chr(10).join(step_rows)}

??? note "Raw Recipe YAML (`{rpath.name}`)"
    ```yaml
{chr(10).join('    ' + ln for ln in rpath.read_text(encoding='utf-8').splitlines())}
    ```
"""
        write_doc(rdoc, rmd)
        recipe_nav_lines.append(f"    * [{rname} — {rtitle}]({rdoc})")
        recipe_table_rows.append(f"| [`{rname}`]({rname}.md) | {rtitle} | `{rver}` | `{rstatus}` | {len(flow)} |")

    # PRC-RCP process windows (MCORE-58): table and flow image generated from the unit's own files, never copied
    prc_dir = ROOT / "platform/process/units/recipes"
    prc_stage = "02-design"
    prc_win_path = prc_dir / prc_stage / "recipes" / "process-windows.yaml"
    prc_block = ""
    if prc_win_path.is_file():
        prc_win = _read_yaml(prc_win_path)
        win_rows = []
        for step, params in (prc_win.get("steps") or {}).items():
            for pname, pv in params.items():
                lo, hi = (pv.get("window") or ["", ""])[:2]
                win_rows.append(f"| {step} | `{pname}` | {pv.get('nominal')} | {lo} – {hi} | {pv.get('unit', '')} "
                                f"| {pv.get('doe', '')} | `{pv.get('orc', '')}` | {pv.get('source', '')} |")
        flow_md = """```mermaid
flowchart TD
    Coat --> Scribe --> Etch --> Dispense --> Place --> Cure --> Probe
```

"""
        prc_block = (
            "\n\n## Process windows (PRC-RCP)\n\n"
            f"Starting windows `{prc_win.get('version', '')}` from "
            f"[`{prc_win_path.relative_to(ROOT).as_posix()}`]({REPO_URL}/blob/main/{prc_win_path.relative_to(ROOT).as_posix()}); "
            "they become frozen values only after the PRC-RCP DOE and the owner's signature (PRC-RCP-R06). "
            "`orc` shows how a value reaches SW-ORC: an action argument, `fixed` in `actions.py`, or `none` (set outside the recipe).\n\n"
            + flow_md
            + "| Step | Parameter | Nominal | Window | Unit | DOE | `orc` | Source |\n|---|---|---|---|---|---|---|---|\n"
            + "\n".join(win_rows)
        )

    write_doc(
        "recipes/index.md",
        "# Recipes & Test Vehicles\n\n"
        "Predefined wafer recipes executed by **SW-ORC** (`mcore_orc/recipes/*.yaml`), with live auto-generated wafer/tool path overlays and animated motion GIFs built from `00-program/layout/placements.yaml` and SW-ORC kinematics.\n\n"
        + cards(("Follow a wafer", "../meta/wafer.md", "Trace TV-1 from cassette to probe."),
                ("Try a smoke run", "e2e-smoke.md", "Inspect the route and motion preview."))
        + "## Predefined Recipes\n\n"
        "| Recipe | Description | Version | Status | Steps |\n|---|---|---|---|---:|\n"
        + "\n".join(recipe_table_rows)
        + "\n\n## Process & Test-Vehicle Units\n\n"
        "- **[PRC-RCP — Process Recipes](../wiki/platform/process/PRC-RCP/index.md)**\n"
        "- **[PRC-TVY — Test Vehicles & Yield](../wiki/platform/process/PRC-TVY/index.md)**\n"
        + prc_block + "\n",
    )

    # ------------------------------------------------------------------ 4. PROGRAM & SPECS
    write_doc("program/milestones.md", milestone_page())
    prog_nav_lines = ["    * [Phases and gates](program/milestones.md)"]
    if (ROOT / "00-program/requirements/system-requirements.md").is_file():
        copy_and_rewrite(ROOT / "00-program/requirements/system-requirements.md", "program/system-requirements.md", repo_to_doc)
        prog_nav_lines.append("    * [System Requirements](program/system-requirements.md)")

    # ICDs
    prog_nav_lines.append("    * Interfaces (ICDs)")
    for p in sorted((ROOT / "00-program/interfaces").glob("ICD-*.md")):
        dst = f"program/interfaces/{p.name}"
        copy_and_rewrite(p, dst, repo_to_doc)
        prog_nav_lines.append(f"        * [{p.stem}]({dst})")

    # ADRs
    prog_nav_lines.append("    * Decisions (ADRs)")
    for p in sorted((ROOT / "00-program/decisions").glob("ADR-[0-9]*.md")):
        dst = f"program/decisions/{p.name}"
        copy_and_rewrite(p, dst, repo_to_doc)
        prog_nav_lines.append(f"        * [{p.stem}]({dst})")

    # Gates
    prog_nav_lines.append("    * Gates")
    for p in sorted((ROOT / "00-program/gates").glob("M*.md")):
        dst = f"program/gates/{p.name}"
        copy_and_rewrite(p, dst, repo_to_doc)
        if p.stem == "MV":
            stages = [u["stage"] for u in unit_meta.values() if u["kind"] in {"electronics", "hardware"}]
            with (OUT / dst).open("a") as gate:
                gate.write(f"\n\n## Current registry\n\n{stages.count('requirements')} of {len(stages)} hardware and electronics units are in requirements. See the [unit registry](../../index.md). The dated assessment above remains historical evidence.\n")
        prog_nav_lines.append(f"        * [{p.stem}]({dst})")

    # BOM & Cost
    prog_nav_lines.append("    * BOM & Manufacturing")
    for fname, label in (
        ("cost-rollup.md", "Cost Roll-up"),
        ("cost-allocations.md", "Cost Allocations"),
        ("carvera-rev1.md", "Carvera Rev-1 Plan"),
    ):
        src = ROOT / "00-program/bom" / fname
        if src.is_file():
            dst = f"program/bom/{fname}"
            copy_and_rewrite(src, dst, repo_to_doc)
            prog_nav_lines.append(f"        * [{label}]({dst})")

    if (ROOT / "00-program/risks.md").is_file():
        copy_and_rewrite(ROOT / "00-program/risks.md", "program/risks.md", repo_to_doc)
        prog_nav_lines.append("    * [Risks](program/risks.md)")

    write_doc(
        "program/index.md",
        """# Program and gates

Use the [program plan](https://github.com/raybello/MCore/blob/main/plan.md) for milestones and the sidebar for individual gate records. Compare project milestones with the stages of an individual unit.

"""
        + cards(("Phases and gates", "milestones.md", "Check dates, evidence and owner decisions."),
                ("System requirements", "system-requirements.md", "Find targets and verification methods."))
        + """## Unit lifecycle

```mermaid
flowchart TD
    Requirements --> Design --> Review{Owner review}
    Review -->|Approved| Build --> Verification --> Release{Owner release}
    Review -->|Revise| Design
```

"""

        "- [Cell Layout & Placements](../overview/cell-layout.md)\n"
        "- [Cost Roll-up](bom/cost-rollup.md) · [Cost Allocations](bom/cost-allocations.md) · [Carvera Rev-1](bom/carvera-rev1.md)\n"
        "- [Risks](risks.md)\n",
    )

    # ------------------------------------------------------------------ 5. CODE REFERENCE (SW-ORC & SW-UI)
    orc_mods = _discover_orc_modules()
    orc_nav_lines: list[str] = ["    * [SW-ORC (Python)](reference/sw-orc/index.md)"]
    orc_table = []
    for dotted, doc_path, py_file in orc_mods:
        short = dotted.removeprefix("mcore_orc.")
        rel_py = py_file.relative_to(ROOT).as_posix()
        write_doc(
            doc_path,
            f"# `{dotted}`\n\n"
            f"Source: [`{rel_py}`]({REPO_URL}/blob/main/{rel_py})\n\n"
            f"::: {dotted}\n",
        )
        orc_nav_lines.append(f"        * [{short}]({doc_path})")
        orc_table.append(f"| [`{dotted}`]({doc_path.removeprefix('reference/sw-orc/')}) | [`{rel_py}`]({REPO_URL}/blob/main/{rel_py}) |")

    write_doc(
        "reference/sw-orc/index.md",
        "# SW-ORC Python API Reference\n\n"
        "Auto-generated directly from Python docstrings and type annotations in `platform/software/units/orchestrator/02-design/orc/mcore_orc/` via `mkdocstrings[python]`.\n\n"
        "| Module | Source |\n|---|---|\n" + "\n".join(orc_table) + "\n",
    )

    # SW-UI TypeDoc
    if not skip_typedoc:
        _run_typedoc()
    ui_nav_lines: list[str] = ["    * [SW-UI (TypeScript)](reference/sw-ui/index.md)"]
    ui_dst = OUT / "reference" / "sw-ui"
    ui_dst.mkdir(parents=True, exist_ok=True)
    ui_modules_list: list[str] = []
    if TYPEDOC_OUT.is_dir() and any(TYPEDOC_OUT.rglob("*.md")):
        shutil.copytree(TYPEDOC_OUT, ui_dst, dirs_exist_ok=True)
        # TypeDoc writes README.md or modules.md; rename to index.md to avoid MkDocs conflict
        if (ui_dst / "modules.md").is_file():
            (ui_dst / "modules.md").replace(ui_dst / "index.md")
            if (ui_dst / "README.md").is_file():
                (ui_dst / "README.md").unlink()
        elif (ui_dst / "README.md").is_file():
            (ui_dst / "README.md").replace(ui_dst / "index.md")
        else:
            write_doc("reference/sw-ui/index.md", "# SW-UI TypeScript API Reference\n\nAuto-generated via TypeDoc.\n")

        # Add top-level module READMEs to nav
        for md in sorted(ui_dst.rglob("*.md")):
            module = md.relative_to(ui_dst).parent
            if module.name in {"functions", "interfaces", "classes", "type-aliases", "variables", "enumerations"}:
                module = module.parent
            prefix = module.as_posix() if module.parts else "SW-UI"
            md.write_text(re.sub(r"^# (.+)$", lambda m: f"# {prefix} · {m[1]}", md.read_text(), count=1, flags=re.M))
            rel = md.relative_to(OUT).as_posix()
            if rel in ("reference/sw-ui/index.md", "reference/sw-ui/modules.md", "reference/sw-ui/README.md"):
                continue
            # Keep nav clean: include module overview files (e.g. lib/api/README.md or lib/api.md)
            sub = md.relative_to(ui_dst)
            if sub.name == "README.md" and len(sub.parts) >= 2:
                label = "/".join(sub.parts[:-1])
                ui_nav_lines.append(f"        * [{label}]({rel})")
                ui_modules_list.append(label)
                for member in sorted(md.parent.glob("*/*.md")):
                    if member.name != "README.md":
                        ui_nav_lines.append(f"            * [{label} · {member.stem}]({member.relative_to(OUT).as_posix()})")
    else:
        write_doc(
            "reference/sw-ui/index.md",
            "# SW-UI TypeScript API Reference\n\n"
            "Run `pnpm --dir platform/software/units/operator-ui/02-design/app install && python3 tools/build_docs.py` to generate TypeDoc API docs from `src/`.\n",
        )

    write_doc(
        "reference/index.md",
        "# Code Reference\n\n"
        "Look up a backend call or follow its consumer in the operator interface. "
        "The build reads the Python docstrings and TypeScript JSDoc directly.\n\n"
        + cards(("SW-ORC · Python", "sw-orc/index.md", f"Explore {len(orc_mods)} orchestrator modules."),
                ("SW-UI · TypeScript", "sw-ui/index.md", f"Browse {len(ui_modules_list)} operator modules.")),
    )

    # ------------------------------------------------------------------ 6. MANUALS (DEDICATED, PLANE-SYNCED)
    manuals_nav_lines: list[str] = []
    manuals_table_rows: list[str] = []

    # 6a. Software Guides (synced via docs/software/plane-pages.yaml)
    manuals_nav_lines.append("    * Software Guides")
    for fname, entry in (sw_plane_cfg.get("pages") or {}).items():
        src = ROOT / "docs/software" / fname
        if not src.is_file():
            continue
        dst = f"manuals/software/{fname}"
        pid = entry.get("page_id")
        plane_badge = f"[Plane Page]({_plane_page_url(pid)})" if pid else "Plane sync pending"
        copy_and_rewrite(
            src, dst, repo_to_doc,
            header=f"!!! tip \"Plane-Synced Manual\"\n    Source: [`docs/software/{fname}`]({REPO_URL}/blob/main/docs/software/{fname}) · {plane_badge} (`MCore · Software · {entry['title']}`)",
        )
        manuals_nav_lines.append(f"        * [{entry['title']}]({dst})")
        manuals_table_rows.append(
            f"| **[{entry['title']}](software/{fname})** | Software Guides | `docs/software/{fname}` | {plane_badge} | {sync_status(src, pid, sw_plane_cfg)} |"
        )

    # 6b. Install, Build & Safety Manuals (synced via gtm/docs/plane-manuals.yaml)
    by_cat: dict[str, list[tuple[str, str]]] = {}
    for key, entry in (manuals_cfg.get("pages") or {}).items():
        src = ROOT / entry["source"]
        if not src.is_file():
            continue
        dst = f"manuals/{key}.md"
        pid = entry.get("page_id")
        plane_badge = f"[Plane Page]({_plane_page_url(pid)})" if pid else "Auto-created on next `main` sync"
        copy_and_rewrite(
            src, dst, repo_to_doc,
            header=f"!!! tip \"Plane-Synced Manual\"\n    Source: [`{entry['source']}`]({REPO_URL}/blob/main/{entry['source']}) · {plane_badge} (`{entry['plane_title']}`)",
        )
        cat = entry.get("category", "General")
        by_cat.setdefault(cat, []).append((entry["title"], dst))
        manuals_table_rows.append(
            f"| **[{entry['title']}]({key}.md)** | {cat} | `{entry['source']}` | {plane_badge} | {sync_status(src, pid, sw_plane_cfg)} |"
        )

    for cat, items in by_cat.items():
        manuals_nav_lines.append(f"    * {cat}")
        for label, dst in items:
            manuals_nav_lines.append(f"        * [{label}]({dst})")

    write_doc(
        "manuals/index.md",
        "# Operations and manuals\n\n"
        "Prepare the lab, check safeguards and trace an operator run. The table links each guide to its Plane copy.\n\n"
        + cards(("Prepare the site", "site-requirements.md", "Review space and utilities."),
                ("Safety architecture", "../meta/safety.md", "Trace interlocks and stop timing."),
                ("Run a recipe", "software/run-a-recipe.md", "Compare the activity tree and results."),
                ("RBPC runner", "rbpc-actions-runner.md", "Investigate a stalled visual refresh."))
        + "## Trace a simulated refusal\n\n"
        "1. In the [run guide](software/run-a-recipe.md), find the second simulated run refused at `di_check`. Read the run log and record the run ID, step and WET lid state. Leave controls unchanged.\n"
        "2. Compare the open lid with **SF-04** in [Hardware interlocks](safety-interlocks.md). The record describes spin and dispense inhibition. A simulated refusal alone cannot verify the hardware circuit.\n"
        "3. If the state disagrees or the refusal recurs on a fresh simulator, send the log to SW-UI and SAF-HAZ for review. For a physical cell, stop here and contact the responsible safety lead. Never bypass the lock.\n\n"
        + "## Manual index and Plane sync\n\n"
        "| Manual | Category | Authoritative Source | Plane Page | Sync status |\n|---|---|---|---|---|\n"
        + "\n".join(manuals_table_rows)
        + "\n\n## How Plane Sync Works\n\n"
        "1. **Single source of truth:** Edit the Markdown file in the repository (`docs/software/*.md`, `gtm/docs/*.md`, `build-guide.md`, or `SAF-HAZ` manuals) — never edit the Plane page by hand.\n"
        "2. **PR validation:** `.github/workflows/gate-check.yml` runs `tools/plane_docs_sync.py --dry-run` against both `docs/software/plane-pages.yaml` and `gtm/docs/plane-manuals.yaml` to verify links, images, and diagrams.\n"
        "3. **Automatic sync on `main`:** `.github/workflows/plane-docs-sync.yml` publishes updated Markdown to Plane top-level pages and updates the links in the Plane wiki index.\n",
    )

    # ------------------------------------------------------------------ 7. SUMMARY.md (literate-nav)
    # Python-Markdown requires 4-space indentation for nested lists; 2 spaces flattens sub-items into top-level tabs.
    for folder in ("meta", "simulation", "styles", "scripts"):
        shutil.copytree(ROOT / "docs" / folder, OUT / folder, dirs_exist_ok=True)
    # Rewrite repo-relative links & copy referenced visuals in docs/simulation/framework/*.md while keeping front matter
    if sim_fw_dir.is_dir():
        for p in sorted(sim_fw_dir.glob("*.md")):
            raw = p.read_text(encoding="utf-8", errors="replace")
            fm = ""
            body = raw
            if raw.startswith("---\n"):
                end = raw.find("\n---\n", 4)
                if end != -1:
                    fm = raw[: end + 5]
                    body = raw[end + 5 :]
            dst_doc = f"simulation/framework/{p.name}"
            rewritten = rewrite_markdown(body, p, dst_doc, repo_to_doc)
            write_doc(dst_doc, fm + rewritten)

    # BaseLoader reads the navigation without evaluating MkDocs' Python extension tags.
    config = yaml.load((ROOT / "mkdocs.yml").read_text(), Loader=yaml.BaseLoader)
    simulation = config["extra"]["simulation_nav"]

    def navigation(entries, depth=1):
        for title, destination in entries.items():
            prefix = "    " * depth + "* "
            if isinstance(destination, dict):
                yield prefix + title
                yield from navigation(destination, depth + 1)
            else:
                yield f"{prefix}[{title}]({destination})"

    simulation_lines = list(navigation(simulation))
    moved = {line.split("](")[-1] for line in simulation_lines if "](" in line}
    software = [line[4:] for line in manuals_nav_lines if "(manuals/software/" in line
                and line.split("](")[-1] not in moved]
    operations = [line for line in manuals_nav_lines
                  if "(manuals/software/" not in line and line.strip() != "* Software Guides"]
    summary = [
        "* [Home](index.md)",
        "    * [Getting started](meta/start.md)",
        "    * [System architecture](meta/architecture.md)",
        "    * [Contributing to the docs](meta/contributing.md)",
        "* [Stations & Units](wiki/index.md)",
        "    * [Station map](wiki/map.md)",
        "    * [Cell Layout & Placements](overview/cell-layout.md)",
        *wiki_nav_lines,
        "* [Recipes](recipes/index.md)",
        "    * [Wafer flow](meta/wafer.md)",
        *recipe_nav_lines,
        "* [Software](meta/software.md)",
        "    * [Inside SW-ORC](meta/orchestrator.md)",
        *software,
        "* [Simulation and RL](simulation/index.md)",
        *simulation_lines,
        "* [Operations](manuals/index.md)",
        "    * [Safety architecture](meta/safety.md)",
        *operations,
        "* [Program](program/index.md)",
        *prog_nav_lines,
        "* [Reference](reference/index.md)",
        "    * Documentation",
        "        * [Publishing pipeline](meta/publishing.md)",
        "        * [Recommendations](meta/recommendations.md)",
        *orc_nav_lines,
        *ui_nav_lines,
    ]
    validate_summary(summary)
    write_doc("SUMMARY.md", "\n".join(summary) + "\n")
    try:
        out_label = OUT.relative_to(ROOT)
    except ValueError:
        out_label = OUT
    print(f"Assembled MkDocs source tree in {out_label} ({len(units)} units, {len(orc_mods)} SW-ORC modules).", flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-typedoc", action="store_true", help="Do not run pnpm typedoc for SW-UI")
    ap.add_argument("--build", action="store_true", help="Run `mkdocs build --strict` after assembling")
    ap.add_argument("--mkdocs-bin", default="mkdocs", help="Path to mkdocs executable (default: mkdocs)")
    args = ap.parse_args(argv)

    build_site(skip_typedoc=args.skip_typedoc)
    if args.build:
        res = subprocess.run([args.mkdocs_bin, "build", "--strict"], cwd=ROOT)
        return res.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
