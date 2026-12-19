"""Hashes of text inputs are the same on a CRLF (Windows, core.autocrlf=true) checkout as on LF (MCORE-265).

On RBPC the ARM-WEE STEP is checked out with CRLF line ends, so its raw hash missed the fork cache and the twin
silently fell back to the coarser GLB fork; the geometry hash of the stored transits differed from Linux too."""
import hashlib

from mcore_orc import cell, paths


def test_text_bytes_normalises_crlf(tmp_path):
    lf, crlf = tmp_path / "lf.step", tmp_path / "crlf.step"
    lf.write_bytes(b"ISO-10303-21;\nHEADER;\nENDSEC;\n")
    crlf.write_bytes(b"ISO-10303-21;\r\nHEADER;\r\nENDSEC;\r\n")
    assert paths.text_bytes(crlf) == paths.text_bytes(lf) == lf.read_bytes()
    assert hashlib.sha256(paths.text_bytes(crlf)).digest() == hashlib.sha256(lf.read_bytes()).digest()


def test_geometry_hash_ignores_line_ends(tmp_path, monkeypatch):
    placements = paths.placements()
    want = cell.geometry_hash()
    crlf = tmp_path / "placements.yaml"
    crlf.write_bytes(paths.text_bytes(placements).replace(b"\n", b"\r\n"))
    monkeypatch.setattr(paths, "placements", lambda: crlf)
    assert cell.geometry_hash() == want
