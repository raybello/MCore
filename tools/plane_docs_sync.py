#!/usr/bin/env python3
"""Publish docs/software/*.md to Plane project pages (MCORE), and check them.

    python3 tools/plane_docs_sync.py --dry-run [--out build/plane-docs]   # build the pages, check links and images
    PLANE_API_KEY=... python3 tools/plane_docs_sync.py --commit <sha>     # publish (CI on main)

Source of truth: the Markdown in docs/software/. Each file listed in docs/software/plane-pages.yaml becomes one
top-level project page named "MCore · Software · <title>" (AGENTS.md 6b: nested pages are invisible in this Plane
UI, so pages stay top-level and the parent "MCore · Software" page links them in a "Software guides" section; the
index "MCore wiki · Start here" already links the parent).

What the build does per page:
* relative links to repository files become GitHub URLs at the commit; links to another synced page become its
  Plane page URL; Plane item links stay as written;
* images become https://raw.githubusercontent.com/raybello/MCore/<commit>/<path> (the merge commit on main);
* each ```mermaid block must be preceded by `<!-- diagram: <name> -->`; it is replaced by the PNG
  docs/software/img/diagrams/<name>.png that docs/software/tools/render_mermaid.mjs exports (mermaid.js);
  diagrams.json holds the SHA-256 of each block's source, so a stale PNG is an error;
* the page starts with "Built from <commit> on <date>" and a link to its Markdown source.

Checks (both modes, before anything is sent): every relative link and image exists in the repository, every
mermaid block has a fresh PNG, every Plane item link goes to /voltpak/browse/MCORE-<n>/. Any failure exits 1.

Publish: pages are found by id (plane-pages.yaml), else by exact name, else created; the ids file is rewritten
when an id changes (CI uploads it as an artefact; commit it to keep runs idempotent by id). If a body edit
returns 503, the workaround of AGENTS.md 6b applies: create a new page, rename the old one "(superseded)", archive it
and repoint the links in the parent page. Rate limits (429, 502) are retried after 60 s. The API key comes from
PLANE_API_KEY and is never printed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "software"
CONFIG = DOCS / "plane-pages.yaml"
DIAGRAMS = DOCS / "img" / "diagrams"
REPO = "raybello/MCore"
GUIDES_HEADING = "Software guides"


# --------------------------------------------------------------------------------------------- mermaid blocks
MERMAID = re.compile(r"<!--\s*diagram:\s*([a-z0-9-]+)\s*-->\s*\n```mermaid\n(.*?)\n```", re.DOTALL)
BARE_MERMAID = re.compile(r"```mermaid\n")


def mermaid_blocks(text: str) -> list[tuple[str, str]]:
    return [(m.group(1), m.group(2)) for m in MERMAID.finditer(text)]


def source_hash(src: str) -> str:
    return hashlib.sha256(src.strip().encode()).hexdigest()


# --------------------------------------------------------------------------------------------- Markdown -> HTML
INLINE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<img>!\[(?P<ialt>[^\]]*)\]\((?P<isrc>[^)\s]+)\))"
    r"|(?P<link>\[(?P<ltext>(?:[^\[\]]|\[[^\]]*\])+)\]\((?P<lhref>[^)\s]+)\))"
    r"|(?P<auto><(?P<aurl>https?://[^>\s]+)>)"
    r"|(?P<strong>\*\*(?P<stext>.+?)\*\*)"
    r"|(?P<em>(?<![\w*])\*(?P<etext>[^*\s][^*]*?)\*(?![\w*]))"
    r"|(?P<br><br\s*/?>)"
)


class Renderer:
    """A small CommonMark subset: headings, paragraphs, lists (two levels), tables, fenced code, quotes, inline
    code, links, images, bold, italic. Enough for docs/software; anything else is shown as text."""

    def __init__(self, src_path: Path, resolve_link, resolve_image, errors: list[str]):
        self.src = src_path
        self.resolve_link = resolve_link
        self.resolve_image = resolve_image
        self.errors = errors

    def inline(self, s: str) -> str:
        out, pos = [], 0
        for m in INLINE.finditer(s):
            out.append(html.escape(s[pos:m.start()], quote=False))
            pos = m.end()
            if m.group("code"):
                out.append(f"<code>{html.escape(m.group('code')[1:-1], quote=False)}</code>")
            elif m.group("img"):
                src = self.resolve_image(self.src, m.group("isrc"))
                out.append(f'<img src="{html.escape(src)}" alt="{html.escape(m.group("ialt"))}" width="100%" height="auto" alignment="center">')
            elif m.group("link"):
                href = self.resolve_link(self.src, m.group("lhref"))
                out.append(f'<a href="{html.escape(href)}">{self.inline(m.group("ltext"))}</a>')
            elif m.group("auto"):
                u = m.group("aurl")
                out.append(f'<a href="{html.escape(u)}">{html.escape(u, quote=False)}</a>')
            elif m.group("strong"):
                out.append(f"<strong>{self.inline(m.group('stext'))}</strong>")
            elif m.group("em"):
                out.append(f"<em>{self.inline(m.group('etext'))}</em>")
            elif m.group("br"):
                out.append("<br>")
        out.append(html.escape(s[pos:], quote=False))
        return "".join(out)

    @staticmethod
    def _cells(line: str) -> list[str]:
        line = line.strip()
        line = line.removeprefix("|")
        if line.endswith("|") and not line.endswith("\\|"):
            line = line[:-1]
        cells, cur, in_code = [], "", False
        for ch in line:
            if ch == "`":
                in_code = not in_code
            if ch == "|" and not in_code and not cur.endswith("\\"):
                cells.append(cur.strip())
                cur = ""
            else:
                cur += ch
        cells.append(cur.strip())
        return [c.replace("\\|", "|") for c in cells]

    def render(self, text: str) -> str:
        lines = text.split("\n")
        out: list[str] = []
        i = 0
        para: list[str] = []

        def flush():
            if para:
                out.append(f"<p>{self.inline(' '.join(x.strip() for x in para))}</p>")
                para.clear()

        while i < len(lines):
            ln = lines[i]
            st = ln.strip()
            if st.startswith("<!--"):
                flush()
                while "-->" not in lines[i]:
                    i += 1
                i += 1
                continue
            if st.startswith("```"):
                flush()
                lang = st[3:].strip()
                body = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    body.append(lines[i])
                    i += 1
                i += 1
                cls = f' class="language-{html.escape(lang)}"' if lang else ""
                out.append(f"<pre><code{cls}>{html.escape(chr(10).join(body), quote=False)}</code></pre>")
                continue
            if not st:
                flush()
                i += 1
                continue
            h = re.match(r"(#{1,6})\s+(.*)", st)
            if h:
                flush()
                n = min(len(h.group(1)), 3)
                out.append(f"<h{n}>{self.inline(h.group(2))}</h{n}>")
                i += 1
                continue
            if st.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
                flush()
                head = self._cells(st)
                rows = []
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    rows.append(self._cells(lines[i]))
                    i += 1
                t = ["<table><tbody><tr>" + "".join(f"<th><p>{self.inline(c)}</p></th>" for c in head) + "</tr>"]
                for r in rows:
                    r = (r + [""] * len(head))[: len(head)]
                    t.append("<tr>" + "".join(f"<td><p>{self.inline(c)}</p></td>" for c in r) + "</tr>")
                t.append("</tbody></table>")
                out.append("".join(t))
                continue
            if re.match(r"^\s*([*-]|\d+\.)\s+", ln):
                flush()
                i = self._list(lines, i, out)
                continue
            if st.startswith(">"):
                flush()
                q = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    q.append(lines[i].strip()[1:].strip())
                    i += 1
                out.append(f"<blockquote><p>{self.inline(' '.join(q))}</p></blockquote>")
                continue
            para.append(ln)
            i += 1
        flush()
        return "".join(out)

    def _list(self, lines: list[str], i: int, out: list[str]) -> int:
        def indent(s: str) -> int:
            return len(s) - len(s.lstrip(" "))

        base = indent(lines[i])
        ordered = bool(re.match(r"^\s*\d+\.", lines[i]))
        items: list[tuple[str, list[str]]] = []
        while i < len(lines):
            ln = lines[i]
            if not ln.strip():
                # a blank line ends the list unless the next line continues it
                if i + 1 < len(lines) and re.match(r"^\s*([*-]|\d+\.)\s+", lines[i + 1]) and \
                        indent(lines[i + 1]) >= base:
                    i += 1
                    continue
                break
            m = re.match(r"^(\s*)([*-]|\d+\.)\s+(.*)", ln)
            if m and indent(ln) == base:
                items.append((m.group(3), []))
            elif m and indent(ln) > base and items:
                items[-1][1].append(ln)
            elif indent(ln) > base and items:
                if items[-1][1]:
                    items[-1][1][-1] += " " + ln.strip()
                else:
                    items[-1] = (items[-1][0] + " " + ln.strip(), items[-1][1])
            else:
                break
            i += 1
        tag = "ol" if ordered else "ul"
        html_items = []
        for text, sub in items:
            inner = f"<p>{self.inline(text)}</p>"
            if sub:
                nested: list[str] = []
                self._list(sub, 0, nested)
                inner += "".join(nested)
            html_items.append(f"<li>{inner}</li>")
        out.append(f"<{tag}>{''.join(html_items)}</{tag}>")
        return i


# --------------------------------------------------------------------------------------------- page building
def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def page_url(cfg: dict, page_id: str) -> str:
    return f"{cfg['base']}/{cfg['workspace']}/projects/{cfg['project']}/pages/{page_id}"


class Builder:
    def __init__(self, cfg: dict, commit: str, date: str, docs_root: Path = DOCS):
        self.cfg = cfg
        self.commit = commit
        self.date = date
        self.docs_root = docs_root
        self.errors: list[str] = []
        self.source_of: dict[str, Path] = {}
        self.doc_key_by_path: dict[Path, str] = {}
        for name, entry in cfg["pages"].items():
            p = (ROOT / entry["source"]).resolve() if entry.get("source") else (docs_root / name).resolve()
            self.source_of[name] = p
            self.doc_key_by_path[p] = name
        self.doc_files = set(self.doc_key_by_path)

    # links -------------------------------------------------------------------------------------------
    def _repo_path(self, src: Path, target: str) -> Path:
        return (src.parent / target).resolve()

    def resolve_link(self, src: Path, href: str) -> str:
        if re.match(r"^[a-z]+:", href) or href.startswith("#"):
            if "plane.raybello.com" in href and "/browse/" not in href and "/pages/" not in href:
                self.errors.append(f"{src.name}: Plane link {href} is not an item (/browse/MCORE-n/) or page link")
            if re.search(r"/browse/MCORE-\d+(?![\d/])", href):
                self.errors.append(f"{src.name}: Plane item link {href} must end with a slash")
            return href
        path, _, frag = href.partition("#")
        p = self._repo_path(src, path)
        try:
            rel = p.relative_to(ROOT)
        except ValueError:
            self.errors.append(f"{src.name}: link {href} leaves the repository")
            return href
        if not p.exists():
            self.errors.append(f"{src.name}: broken link {href} ({rel} does not exist)")
            return href
        if p in self.doc_key_by_path:
            pid = self.cfg["pages"][self.doc_key_by_path[p]].get("page_id")
            if pid:
                return page_url(self.cfg, pid) + (f"#{frag}" if frag else "")
        kind = "tree" if p.is_dir() else "blob"
        return f"https://github.com/{REPO}/{kind}/{self.commit}/{rel.as_posix()}" + (f"#{frag}" if frag else "")

    def resolve_image(self, src: Path, target: str) -> str:
        if re.match(r"^https?://", target):
            return target
        p = self._repo_path(src, target)
        if not p.is_file():
            self.errors.append(f"{src.name}: missing image {target}")
            return target
        return self.raw(p.relative_to(ROOT).as_posix())

    def raw(self, rel: str) -> str:
        return f"https://raw.githubusercontent.com/{REPO}/{self.commit}/{rel}"

    # diagrams ----------------------------------------------------------------------------------------
    def check_diagrams(self, name: str, text: str) -> str:
        manifest = json.loads((DIAGRAMS / "diagrams.json").read_text()) if (DIAGRAMS / "diagrams.json").exists() else {}
        n_named = len(mermaid_blocks(text))
        n_all = len(BARE_MERMAID.findall(text))
        if n_named != n_all:
            self.errors.append(f"{name}: {n_all - n_named} mermaid block(s) without a `<!-- diagram: name -->` line")

        def repl(m: re.Match) -> str:
            d, src = m.group(1), m.group(2)
            png = DIAGRAMS / f"{d}.png"
            if not png.is_file():
                self.errors.append(f"{name}: diagram {d}: {png.relative_to(ROOT)} missing (run render_mermaid.mjs)")
            elif manifest.get(d) != source_hash(src):
                self.errors.append(f"{name}: diagram {d}: PNG is stale (source changed; run render_mermaid.mjs)")
            return f"![Diagram: {d}]({self.raw(png.relative_to(ROOT).as_posix())})"

        return MERMAID.sub(repl, text)

    # one page ----------------------------------------------------------------------------------------
    def build(self, name: str) -> tuple[str, str]:
        src = self.source_of[name]
        text = src.read_text()
        text = self.check_diagrams(name, text)
        title_m = re.match(r"#\s+(.*)\n", text)
        body = text[title_m.end():] if title_m else text
        r = Renderer(src, self.resolve_link, self.resolve_image, self.errors)
        rel = src.relative_to(ROOT).as_posix()
        short = self.commit[:7]
        head = (f"<p><em>Built from <a href=\"https://github.com/{REPO}/commit/{self.commit}\">{short}</a> on "
                f"{self.date} · source <a href=\"https://github.com/{REPO}/blob/{self.commit}/{rel}\">{rel}</a> · "
                f"synced by <code>tools/plane_docs_sync.py</code> (CI on main; do not edit here)</em></p>")
        return self.cfg["pages"][name]["title"], head + r.render(body)


# --------------------------------------------------------------------------------------------- Plane client
class PlaneError(RuntimeError):
    def __init__(self, status: int, msg: str):
        super().__init__(f"HTTP {status}: {msg}")
        self.status = status


class Plane:
    def __init__(self, cfg: dict, key: str):
        self.api = f"{cfg['base']}/api/v1/workspaces/{cfg['workspace']}/projects/{cfg['project']}"
        self._key = key

    def call(self, method: str, path: str, body: dict | None = None, retries: int = 3) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(retries + 1):
            req = urllib.request.Request(self.api + path, data=data, method=method,
                                         headers={"X-API-Key": self._key, "Content-Type": "application/json",
                                                  "User-Agent": "mcore-plane-docs-sync"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    raw = r.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:300]
                if e.code in (429, 502) and attempt < retries:
                    print(f"  {method} {path}: HTTP {e.code}, retry in 60 s", flush=True)
                    time.sleep(60)
                    continue
                raise PlaneError(e.code, msg) from None
            except urllib.error.URLError as e:
                if attempt < retries:
                    print(f"  {method} {path}: {e.reason}, retry in 60 s", flush=True)
                    time.sleep(60)
                    continue
                raise PlaneError(0, str(e.reason)) from None
        raise AssertionError("unreachable")

    def pages(self) -> list[dict]:
        all_pages: list[dict] = []
        cursor: str | None = None
        seen_cursors: set[str] = set()
        for _ in range(20):
            qs = f"/pages/?per_page=100{f'&cursor={cursor}' if cursor else ''}"
            res = self.call("GET", qs)
            if isinstance(res, list):
                all_pages.extend(res)
                break
            all_pages.extend(res.get("results", []))
            nxt = res.get("next_cursor") if res.get("next_page_results") else None
            if not nxt or nxt in seen_cursors:
                break
            seen_cursors.add(nxt)
            cursor = nxt
        return all_pages

    def get(self, pid: str) -> dict:
        return self.call("GET", f"/pages/{pid}/")

    def create(self, name: str, body: str) -> dict:
        return self.call("POST", "/pages/", {"name": name, "description_html": body})

    def update(self, pid: str, **fields) -> dict:
        return self.call("PATCH", f"/pages/{pid}/", fields, retries=1)

    def archive(self, pid: str) -> None:
        self.call("POST", f"/pages/{pid}/archive/")


def _update_link_page(plane: Plane, pid: str, body_html: str, label: str, backoff: tuple[float, ...] = (5.0, 15.0)) -> bool:
    """Update a shared parent/index page, retrying transient HTTP 503 without superseding the root wiki page."""
    for attempt in range(len(backoff) + 1):
        try:
            plane.update(pid, description_html=body_html)
            return True
        except PlaneError as e:
            if e.status != 503:
                raise
            if attempt < len(backoff):
                print(f"  {label} ({pid}): HTTP 503, retry in {backoff[attempt]:.0f} s", flush=True)
                time.sleep(backoff[attempt])
                continue
            print(f"::warning::{label} ({pid}) returned HTTP 503 after retries; child pages were still synced", flush=True)
            return False
    return False


def guides_section(cfg: dict, built: dict[str, str], commit: str, date: str, config_rel: str = "docs/software/") -> str:
    heading = cfg.get("guides_heading", GUIDES_HEADING)
    items = "".join(
        f'<li><p><a href="{page_url(cfg, built[n])}">{html.escape(cfg["pages"][n]["title"])}</a>: '
        f'{html.escape(cfg["pages"][n].get("summary", ""))}</p></li>' for n in cfg["pages"] if n in built)
    return (f"<h1>{html.escape(heading)}</h1><p><em>Synced by CI from <code>{html.escape(config_rel)}</code> at "
            f'<a href="https://github.com/{REPO}/commit/{commit}">{commit[:7]}</a>, {date}. A stale commit here means '
            f"the plane-docs-sync workflow failed (AGENTS.md 6b).</em></p><ul>{items}</ul>")


def splice_guides(parent_html: str, section: str, heading: str = GUIDES_HEADING) -> str:
    """Replace the guides/manuals section (its h1 up to the next h1) or insert it before the first h1 after the
    page title."""
    h1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.DOTALL)
    heads = list(h1.finditer(parent_html))
    for k, m in enumerate(heads):
        if re.sub("<[^>]+>", "", m.group(1)).strip() == heading:
            end = heads[k + 1].start() if k + 1 < len(heads) else len(parent_html)
            return parent_html[:m.start()] + section + parent_html[end:]
    if len(heads) >= 2:
        return parent_html[:heads[1].start()] + section + parent_html[heads[1].start():]
    return parent_html + section


# --------------------------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(CONFIG), help="YAML page registry (default: docs/software/plane-pages.yaml)")
    ap.add_argument("--dry-run", action="store_true", help="build and check only; no network, no key needed")
    ap.add_argument("--commit", default="", help="commit the pages are built from (default: HEAD)")
    ap.add_argument("--out", default="", help="write the built HTML pages here (dry run artefact)")
    a = ap.parse_args(argv)

    cfg_path = Path(a.config).resolve()
    cfg_label = str(cfg_path.relative_to(ROOT)) if cfg_path.is_relative_to(ROOT) else cfg_path.name
    cfg = yaml.safe_load(cfg_path.read_text())
    is_default_sw = cfg_path == CONFIG.resolve()
    commit = a.commit or git("rev-parse", "HEAD")
    date = dt.datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", commit)), dt.UTC).strftime("%Y-%m-%d")
    b = Builder(cfg, commit, date, docs_root=cfg_path.parent)
    missing = [n for n, p in b.source_of.items() if not p.is_file()]
    b.errors += [f"{cfg_path.name} lists {n} ({b.source_of[n].relative_to(ROOT)}), which does not exist" for n in missing]
    pages = {name: b.build(name) for name in cfg["pages"] if name not in missing}
    if is_default_sw:
        unlisted = sorted(p.name for p in DOCS.glob("*.md") if p.name not in cfg["pages"] and p.name != "README.md")
        if unlisted:
            b.errors.append(f"docs/software/*.md not in plane-pages.yaml: {', '.join(unlisted)}")
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for name, (title, body) in pages.items():
            fname = name if name.endswith(".html") else (name.replace(".md", ".html") if name.endswith(".md") else f"{name}.html")
            (out / fname).write_text(
                f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title><h1>{html.escape(title)}</h1>"
                + body)
    if b.errors:
        print("docs check FAILED:")
        for e in b.errors:
            print("  -", e)
        return 1
    print(f"docs check ok: {len(pages)} pages built from {commit[:7]} ({date}) [{cfg_label}]")
    if a.dry_run:
        return 0

    key = os.environ.get("PLANE_API_KEY", "")
    if not key:
        print("PLANE_API_KEY is not set")
        return 2
    plane = Plane(cfg, key)
    existing = {p["name"]: p for p in plane.pages() if not p.get("archived_at")}
    changed = False
    ids: dict[str, str] = {}
    superseded: dict[str, str] = {}
    # first pass: make sure every page exists, so cross-links can use the final ids
    for name in cfg["pages"]:
        entry = cfg["pages"][name]
        full = entry.get("plane_title") or f"{cfg.get('title_prefix', '')}{entry['title']}"
        pid = entry.get("page_id")
        if pid:
            try:
                p = plane.get(pid)
                if p.get("archived_at"):
                    pid = None
            except PlaneError as e:
                if e.status != 404:
                    raise
                pid = None
        if not pid and full in existing:
            pid = existing[full]["id"]
        if not pid:
            pid = plane.create(full, "<p>Being built by tools/plane_docs_sync.py</p>")["id"]
            print(f"  created {full}")
        if pid != entry.get("page_id"):
            entry["page_id"] = pid
            changed = True
        ids[name] = pid
    b = Builder(cfg, commit, date, docs_root=cfg_path.parent)  # rebuild with the final ids for cross-page links
    for name in cfg["pages"]:
        entry = cfg["pages"][name]
        full = entry.get("plane_title") or f"{cfg.get('title_prefix', '')}{entry['title']}"
        _, body = b.build(name)
        pid = ids[name]
        try:
            plane.update(pid, name=full, description_html=body)
            print(f"  updated {full}: {page_url(cfg, pid)}")
        except PlaneError as e:
            if e.status != 503:
                raise
            # AGENTS.md 6b workaround: new page, old one renamed "(superseded)" and archived, links repointed
            new = plane.create(full, body)["id"]
            try:
                plane.update(pid, name=f"{full} (superseded)")
            except PlaneError as rename_err:
                if rename_err.status != 503:
                    raise
            plane.archive(pid)
            superseded[pid] = new
            ids[name] = entry["page_id"] = new
            changed = True
            print(f"  503 on {full}: superseded {pid} by {new}: {page_url(cfg, new)}")
    heading = cfg.get("guides_heading", GUIDES_HEADING)
    parent = plane.get(cfg["parent_page_id"])
    phtml = parent.get("description_html") or ""
    for old, new in superseded.items():
        phtml = phtml.replace(old, new)
    phtml = splice_guides(phtml, guides_section(cfg, ids, commit, date, cfg_label), heading=heading)
    if _update_link_page(plane, cfg["parent_page_id"], phtml, "parent page"):
        print(f"  parent page linked: {page_url(cfg, cfg['parent_page_id'])}")
    if superseded:
        index = plane.get(cfg["index_page_id"])
        ih = index.get("description_html") or ""
        if any(old in ih for old in superseded):
            for old, new in superseded.items():
                ih = ih.replace(old, new)
            if _update_link_page(plane, cfg["index_page_id"], ih, "index page"):
                print("  index repointed")
    if changed:
        header = "".join(ln + "\n" for ln in cfg_path.read_text().splitlines() if ln.startswith("#"))
        cfg_path.write_text(header + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
        print(f"  page ids changed: {cfg_label} rewritten (commit it)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
