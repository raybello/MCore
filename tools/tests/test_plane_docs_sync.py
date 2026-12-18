"""Regression tests for plane-docs-sync workflow, capture scripts, and tools/plane_docs_sync.py (MCORE-259)."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SYNC_SCRIPT = ROOT / "tools" / "plane_docs_sync.py"
CAPTURE_SH = ROOT / "docs" / "software" / "tools" / "capture.sh"
CAPTURE_MJS = ROOT / "docs" / "software" / "tools" / "capture_guide.mjs"
WORKFLOW_YML = ROOT / ".github" / "workflows" / "plane-docs-sync.yml"


def _load_sync_module():
    spec = importlib.util.spec_from_file_location("plane_docs_sync", SYNC_SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_capture_sh_syntax_and_credential_handling():
    res = subprocess.run(["bash", "-n", str(CAPTURE_SH)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    text = CAPTURE_SH.read_text()
    assert "MCORE_CAPTURE_PASSWORD=" in text
    assert "token_hex" in text
    assert "--password " not in text, "capture.sh must pass password via env var, never bare --password"


@pytest.mark.parametrize(
    "pw",
    ["-abc123", "--flag", "-", "-_0123456789", "normalPass!"],
)
def test_capture_guide_parse_args_handles_leading_dash_passwords(pw: str):
    mjs_url = CAPTURE_MJS.resolve().as_uri()
    script = f"""
import {{ parseCaptureArgs }} from {json.dumps(mjs_url)};
const pw = {json.dumps(pw)};
const base = ["--cell", "http://127.0.0.1:8792", "--user", "op", "--out", "/tmp/out"];

const a = parseCaptureArgs(base, {{ MCORE_CAPTURE_PASSWORD: pw }});
const b = parseCaptureArgs([...base, "--password", pw], {{}});
const c = parseCaptureArgs([...base, `--password=${{pw}}`], {{}});

console.log(JSON.stringify({{ a: a.password, b: b.password, c: c.password }}));
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data == {"a": pw, "b": pw, "c": pw}


def test_capture_guide_parse_args_rejects_missing_password():
    mjs_url = CAPTURE_MJS.resolve().as_uri()
    script = f"""
import {{ parseCaptureArgs }} from {json.dumps(mjs_url)};
parseCaptureArgs(["--cell", "http://127.0.0.1:8792", "--user", "op", "--out", "/tmp/out"], {{}});
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
    assert res.returncode != 0
    assert "MCORE_CAPTURE_PASSWORD" in res.stderr


@pytest.mark.parametrize(
    "config_rel",
    ["docs/software/plane-pages.yaml", "gtm/docs/plane-manuals.yaml"],
)
def test_plane_docs_sync_dry_run_both_configs_and_full_width_images(tmp_path: Path, config_rel: str):
    out_dir = tmp_path / "out"
    res = subprocess.run(
        [sys.executable, str(SYNC_SCRIPT), "--dry-run", "--config", str(ROOT / config_rel), "--out", str(out_dir)],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert res.returncode == 0, f"stdout:\n{res.stdout}\nstderr:\n{res.stderr}"
    html_files = list(out_dir.glob("*.html"))
    assert html_files, "expected dry-run to render HTML files"
    img_re = re.compile(r"<img\b[^>]*>")
    for hf in html_files:
        for tag in img_re.findall(hf.read_text()):
            assert 'width="100%"' in tag, f"non-full-width image in {hf.name}: {tag}"
            assert 'height="auto"' in tag, f"missing height=auto in {hf.name}: {tag}"
            assert 'alignment="center"' in tag, f"missing alignment=center in {hf.name}: {tag}"


def test_plane_docs_sync_null_page_id_creation_and_yaml_rewrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    pds = _load_sync_module()
    md = ROOT / "gtm" / "docs" / "site-requirements.md"
    assert md.is_file()

    cfg_path = tmp_path / "manuals.yaml"
    cfg_path.write_text(
        "# Header comment preserved\n"
        + yaml.safe_dump(
            {
                "base": "https://plane.raybello.com",
                "workspace": "voltpak",
                "project": "proj-1",
                "index_page_id": "idx-1",
                "parent_page_id": "parent-1",
                "guides_heading": "Manuals",
                "title_prefix": "",
                "pages": {
                    "site-requirements": {
                        "source": "gtm/docs/site-requirements.md",
                        "plane_title": "MCore · Manual · Site requirements",
                        "title": "Site requirements",
                        "summary": "site reqs",
                        "page_id": None,
                    }
                },
            },
            sort_keys=False,
        )
    )

    class FakePlane:
        def __init__(self, cfg, key):
            self.created = []
            self.updated = []

        def pages(self):
            return []

        def get(self, pid):
            return {"id": pid, "name": "Parent", "description_html": "<h1>Start</h1><h1>Other</h1>"}

        def create(self, name, body):
            self.created.append((name, body))
            return {"id": "new-page-id-123"}

        def update(self, pid, **fields):
            self.updated.append((pid, fields))
            return {"id": pid}

        def archive(self, pid):
            raise AssertionError("should not archive")

    monkeypatch.setattr(pds, "Plane", FakePlane)
    monkeypatch.setenv("PLANE_API_KEY", "test-secret-not-printed")

    rc = pds.main(["--config", str(cfg_path)])
    assert rc == 0
    written = cfg_path.read_text()
    assert written.startswith("# Header comment preserved\n")
    reloaded = yaml.safe_load(written)
    assert reloaded["pages"]["site-requirements"]["page_id"] == "new-page-id-123"


def test_plane_docs_sync_503_supersede_child_and_resilient_parent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    pds = _load_sync_module()

    cfg_path = tmp_path / "pages.yaml"
    cfg_path.write_text(
        "# Test header\n"
        + yaml.safe_dump(
            {
                "base": "https://plane.raybello.com",
                "workspace": "voltpak",
                "project": "proj-1",
                "index_page_id": "idx-1",
                "parent_page_id": "parent-1",
                "guides_heading": "Manuals",
                "title_prefix": "",
                "pages": {
                    "site-requirements": {
                        "source": "gtm/docs/site-requirements.md",
                        "plane_title": "MCore · Manual · Site requirements",
                        "title": "Site requirements",
                        "summary": "site reqs",
                        "page_id": "old-page-id",
                    }
                },
            },
            sort_keys=False,
        )
    )

    archived = []

    class FakePlane503:
        def __init__(self, cfg, key):
            pass

        def pages(self):
            return []

        def get(self, pid):
            return {"id": pid, "name": pid, "description_html": f"<h1>Top</h1><p>Link old-page-id</p>"}

        def create(self, name, body):
            return {"id": "superseded-new-id"}

        def update(self, pid, **fields):
            if pid in ("old-page-id", "parent-1", "idx-1"):
                raise pds.PlaneError(503, "live editor locked")
            return {"id": pid}

        def archive(self, pid):
            archived.append(pid)

    monkeypatch.setattr(pds, "Plane", FakePlane503)
    monkeypatch.setattr(pds.time, "sleep", lambda _: None)
    monkeypatch.setenv("PLANE_API_KEY", "test-secret")

    rc = pds.main(["--config", str(cfg_path)])
    assert rc == 0
    assert archived == ["old-page-id"]
    reloaded = yaml.safe_load(cfg_path.read_text())
    assert reloaded["pages"]["site-requirements"]["page_id"] == "superseded-new-id"
    out = capsys.readouterr().out
    assert "::warning::parent page" in out


def test_plane_pages_pagination():
    pds = _load_sync_module()
    plane = pds.Plane({"base": "https://example.com", "workspace": "w", "project": "p"}, "k")
    responses = [
        {"results": [{"id": "1", "name": "A"}], "next_page_results": True, "next_cursor": "c2"},
        {"results": [{"id": "2", "name": "B"}], "next_page_results": False, "next_cursor": None},
    ]
    with mock.patch.object(plane, "call", side_effect=responses) as m:
        got = plane.pages()
    assert [p["id"] for p in got] == ["1", "2"]
    assert m.call_count == 2


def test_plane_docs_sync_rejects_broken_links_and_bad_plane_urls(tmp_path: Path):
    pds = _load_sync_module()
    cfg = {
        "base": "https://plane.raybello.com",
        "workspace": "voltpak",
        "project": "p",
        "pages": {},
    }
    b = pds.Builder(cfg, "deadbeef", "2026-12-17", docs_root=tmp_path)
    src = ROOT / "docs" / "software" / "architecture.md"
    b.resolve_link(src, "does-not-exist-anywhere.md")
    b.resolve_link(src, "https://plane.raybello.com/voltpak/browse/MCORE-259")  # missing trailing slash
    b.resolve_link(src, "https://plane.raybello.com/voltpak/projects/p/issues/")  # issue list, not item
    assert len(b.errors) == 3


def test_workflow_hardening_invariants():
    wf = yaml.safe_load(WORKFLOW_YML.read_text())
    shots_steps = wf["jobs"]["screenshots"]["steps"]
    cap_step = next(s for s in shots_steps if "Capture the guide screenshots" in s.get("name", ""))
    assert "x24" in cap_step["run"], "xvfb-run must specify a 24-bit screen for Electron screenshots"
    assert "MCORE_CAPTURE_MEASURE" in cap_step.get("env", {}), "CI must redirect measure JSON out of git tree"
    assert wf["jobs"]["sync"].get("permissions", {}).get("contents") == "write"
