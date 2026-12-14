#!/usr/bin/env python3
"""MCore shared CAD renderer (ADR-0018, AGENTS.md 6a). Headless, deterministic, no GPU.

Library (used by tools/assemble_cell.py) and command line for unit agents:

  python3 tools/render.py part <file.step> [--views iso,front,top,right] [--unit UNIT] [-o out.png]
      one sheet with the requested views of a part or assembly STEP, coloured from 00-program/layout/materials.yaml
  python3 tools/render.py assembly <file.step> ...          same as `part`, default views iso,front,right,top
  python3 tools/render.py diff <repo/path.step> --before <git-ref> [--after <git-ref>|WORKTREE] [-o out.png]
      before/after pair of one STEP from two git refs, same camera, bounding box and volume in the captions
  python3 tools/render.py gif <file.step>... --move "<glob>[,<glob>]" --axis x|y|z|rx|ry|rz --range A B [-o out.gif]
      motion GIF: the matching parts move through the range; --collide marks frames where they hit the rest (red)
  python3 tools/render.py gif --script mod.py:func --param NAME --range A B [-o out.gif]
      motion GIF of a CadQuery parameter sweep: func(**{NAME: value}) returns a Workplane, Shape, Assembly or a
      list of (name, shape) pairs
  python3 tools/render.py glb <file.step> --unit UNIT [-o out.glb]
      Blender-ready GLB with the materials of materials.yaml (glTF: metres, Y up; Blender restores Z up)

Units mm, Z up. Renderer: numpy z-buffer rasteriser with supersampling, two-sided Lambert shading, outline pass and
order-independent transparency; labels with Pillow. Same inputs give the same PNG bytes.
"""
from __future__ import annotations

import argparse
import fnmatch
import importlib.util
import math
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MATERIALS = ROOT / "00-program" / "layout" / "materials.yaml"

# ------------------------------------------------------------------------------------------------
# Geometry containers
# ------------------------------------------------------------------------------------------------


@dataclass
class Part:
    """One leaf solid (or compound) of a STEP file, already placed in the file's frame."""
    name: str
    shape: object                     # OCP TopoDS_Shape
    colour: tuple | None = None       # (r, g, b) 0..1 from the STEP, if any


@dataclass
class Look:
    material: str = "unspecified"
    colour: tuple = (0.62, 0.64, 0.66)
    finish: str = "matte"
    opacity: float = 1.0
    metallic: float = 0.0
    roughness: float = 0.6
    source: str = "default"           # materials.yaml pattern, "step" or "default"


@dataclass
class Mesh:
    name: str                         # "<UNIT>/<part>"
    vertices: np.ndarray              # (N, 3) float64, mm, world frame
    faces: np.ndarray                 # (M, 3) int
    look: Look = field(default_factory=Look)
    outline: bool = False             # draw the bounding-box edges (envelopes)
    label: str | None = None          # text drawn at the top centre (envelopes)


# ------------------------------------------------------------------------------------------------
# STEP reading (XCAF: keeps instance names, locations and colours)
# ------------------------------------------------------------------------------------------------


def read_step(path: Path) -> list[Part]:
    from OCP.IFSelect import IFSelect_ReturnStatus
    from OCP.Quantity import Quantity_Color
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label, TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

    path = Path(path).resolve()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(True)
    if reader.ReadFile(str(path)) != IFSelect_ReturnStatus.IFSelect_RetDone:
        raise RuntimeError(f"cannot read STEP {path}")
    reader.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def name_of(lab) -> str | None:
        attr = TDataStd_Name()
        if lab.FindAttribute(TDataStd_Name.GetID_s(), attr):
            text = attr.Get().ToExtString().strip()
            return text or None
        return None

    def colour_of(lab) -> tuple | None:
        c = Quantity_Color()
        for kind in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if ct.GetColor_s(lab, kind, c):
                return (c.Red(), c.Green(), c.Blue())
        return None

    parts: list[Part] = []

    def walk(lab, loc, inherited_colour, fallback_name):
        real = lab
        if st.IsReference_s(lab):
            ref = TDF_Label()
            st.GetReferredShape_s(lab, ref)
            real = ref
            loc = loc.Multiplied(st.GetLocation_s(lab))
        colour = colour_of(lab) or colour_of(real) or inherited_colour
        name = name_of(lab) or name_of(real) or fallback_name
        if st.IsAssembly_s(real):
            kids = TDF_LabelSequence()
            st.GetComponents_s(real, kids)
            for i in range(1, kids.Length() + 1):
                walk(kids.Value(i), loc, colour, f"{name}_{i}")
            return
        shape = st.GetShape_s(real)
        if shape.IsNull():
            return
        parts.append(Part(name=name, shape=shape.Moved(loc), colour=colour))

    free = TDF_LabelSequence()
    st.GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        lab = free.Value(i)
        walk(lab, TopLoc_Location(), None, path.stem if free.Length() == 1 else f"{path.stem}_{i}")
    if len(parts) == 1 and parts[0].name.startswith("Open CASCADE"):
        parts[0].name = path.stem
    # unique names (instances of one product share a name)
    seen: dict[str, int] = {}
    for p in parts:
        n = seen.get(p.name, 0)
        seen[p.name] = n + 1
        if n:
            p.name = f"{p.name}#{n}"
    return parts


def tessellate(shape, tol: float | None = None, ang: float = 0.35) -> tuple[np.ndarray, np.ndarray]:
    """Triangle mesh of an OCP shape: (vertices (N,3), faces (M,3)), outward-oriented."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRep import BRep_Tool
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    if tol is None:
        box = Bnd_Box()
        BRepBndLib.Add_s(shape, box)
        if box.IsVoid():
            return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
        x0, y0, z0, x1, y1, z1 = box.Get()
        tol = min(max(0.05, 0.003 * math.dist((x0, y0, z0), (x1, y1, z1))), 2.0)
    BRepMesh_IncrementalMesh(shape, tol, False, ang, True)
    verts, faces, offset = [], [], 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        exp.Next()
        if tri is None:
            continue
        trsf = loc.Transformation()
        n = tri.NbNodes()
        v = np.empty((n, 3))
        for i in range(1, n + 1):
            p = tri.Node(i).Transformed(trsf)
            v[i - 1] = (p.X(), p.Y(), p.Z())
        m = tri.NbTriangles()
        f = np.empty((m, 3), dtype=np.int64)
        for i in range(1, m + 1):
            f[i - 1] = tri.Triangle(i).Get()
        f -= 1
        if face.Orientation() == TopAbs_REVERSED:
            f = f[:, ::-1]
        verts.append(v)
        faces.append(f + offset)
        offset += n
    if not verts:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    return np.vstack(verts), np.vstack(faces)


def box_mesh(lo, hi) -> tuple[np.ndarray, np.ndarray]:
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return v, f


def shape_stats(parts: list[Part]) -> tuple[float, tuple]:
    """Total volume (mm³) and bounding box (min xyz, max xyz) of a list of parts."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    box, vol = Bnd_Box(), 0.0
    for p in parts:
        BRepBndLib.Add_s(p.shape, box)
        g = GProp_GProps()
        BRepGProp.VolumeProperties_s(p.shape, g)
        vol += abs(g.Mass())
    if box.IsVoid():
        return 0.0, ((0, 0, 0), (0, 0, 0))
    x0, y0, z0, x1, y1, z1 = box.Get()
    return vol, ((x0, y0, z0), (x1, y1, z1))


# ------------------------------------------------------------------------------------------------
# Transforms
# ------------------------------------------------------------------------------------------------


def transform(position=(0, 0, 0), rotation=(0, 0, 0)) -> np.ndarray:
    """4x4 matrix: rotate about X, then Y, then Z (fixed axes, degrees), then translate (mm)."""
    rx, ry, rz = (math.radians(a) for a in rotation)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    rot_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    rot_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rot_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = rot_z @ rot_y @ rot_x
    m[:3, 3] = position
    return m


def apply(m: np.ndarray, v: np.ndarray) -> np.ndarray:
    return v @ m[:3, :3].T + m[:3, 3]


def occ_trsf(m: np.ndarray):
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(*m[0, :4], *m[1, :4], *m[2, :4])
    return t


def move_shape(shape, m: np.ndarray):
    from OCP.TopLoc import TopLoc_Location
    return shape.Moved(TopLoc_Location(occ_trsf(m)))


# ------------------------------------------------------------------------------------------------
# Materials (00-program/layout/materials.yaml)
# ------------------------------------------------------------------------------------------------


def hex_rgb(text: str) -> tuple:
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Materials:
    def __init__(self, path: Path = MATERIALS):
        data = yaml.safe_load(path.read_text()) if path.exists() else {}
        self.library: dict = data.get("library") or {}
        self.parts: dict = data.get("parts") or {}
        self.default: dict = data.get("default") or {}
        self.envelope: dict = data.get("envelope") or {}

    def _look(self, spec, source: str) -> Look:
        if isinstance(spec, str):
            if spec not in self.library:
                raise KeyError(f"materials.yaml: unknown library material '{spec}' ({source})")
            spec = self.library[spec]
        base = dict(self.default)
        base.update(spec or {})
        return Look(material=str(base.get("material", "unspecified")), colour=hex_rgb(str(base.get("colour", "#9EA3A8"))),
                    finish=str(base.get("finish", "matte")), opacity=float(base.get("opacity", 1.0)),
                    metallic=float(base.get("metallic", 0.0)), roughness=float(base.get("roughness", 0.6)),
                    source=source)

    def resolve(self, unit: str, part: Part | str) -> Look:
        name = part if isinstance(part, str) else part.name
        key = f"{unit}/{name}"
        for pattern, spec in self.parts.items():
            if fnmatch.fnmatchcase(key, pattern):
                return self._look(spec, pattern)
        look = self._look({}, "default")
        if not isinstance(part, str) and part.colour is not None:
            look.colour, look.source = tuple(part.colour), "step"
        return look

    def envelope_look(self) -> Look:
        return self._look(self.envelope or {"colour": "#4C8BF5", "opacity": 0.22, "material": "envelope"}, "envelope")


def meshes_from_parts(parts: list[Part], unit: str, materials: Materials, m: np.ndarray | None = None,
                      tol: float | None = None) -> list[Mesh]:
    out = []
    for p in parts:
        v, f = tessellate(p.shape, tol)
        if len(f) == 0:
            continue
        if m is not None:
            v = apply(m, v)
        out.append(Mesh(name=f"{unit}/{p.name}", vertices=v, faces=f, look=materials.resolve(unit, p)))
    return out


# ------------------------------------------------------------------------------------------------
# Camera and software rasteriser
# ------------------------------------------------------------------------------------------------

# (azimuth, elevation) in degrees. The eye sits at azimuth 0 in front of the bench (-Y) looking toward +Y;
# positive azimuth moves the eye toward +X (right). Elevation is the eye's angle above the XY plane.
VIEWS = {
    "iso": (35.0, 28.0),        # front-right, above: the operator's view of the cell
    "iso-left": (-35.0, 28.0),
    "iso-back": (215.0, 28.0),
    "front": (0.0, 0.0),
    "back": (180.0, 0.0),
    "right": (90.0, 0.0),
    "left": (-90.0, 0.0),
    "top": (0.0, 90.0),
    "bottom": (0.0, -90.0),
}


@dataclass
class Camera:
    view: str = "iso"
    azimuth: float = 35.0
    elevation: float = 28.0
    bounds: tuple | None = None      # (lo, hi) to frame; None = fit the meshes
    margin: float = 0.06

    @classmethod
    def named(cls, view: str, bounds=None) -> "Camera":
        az, el = VIEWS[view]
        return cls(view=view, azimuth=az, elevation=el, bounds=bounds)

    def basis(self):
        az, el = math.radians(self.azimuth), math.radians(self.elevation)
        eye = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        d = -eye                                            # viewing direction, into the scene
        up_hint = np.array([0.0, 0.0, 1.0]) if abs(self.elevation) < 89.0 else np.array([0.0, 1.0, 0.0])
        right = np.cross(d, up_hint)
        right /= np.linalg.norm(right)
        up = np.cross(right, d)
        return right, up, d


def _bbox_of(meshes: list[Mesh]):
    pts = np.vstack([m.vertices for m in meshes]) if meshes else np.zeros((1, 3))
    return pts.min(0), pts.max(0)


def _fragments(sx, sy, z, w, h, chunk=3_000_000):
    """Yield (pixel index, depth, triangle index) for every covered pixel centre of every triangle.

    sx, sy, z: (M, 3) screen coordinates and depth per vertex. Triangles are bucketed by bounding-box size so the
    work is vectorised; pixel centres are at +0.5.
    """
    x0 = np.floor(sx.min(1)).astype(np.int64)
    y0 = np.floor(sy.min(1)).astype(np.int64)
    x1 = np.ceil(sx.max(1)).astype(np.int64)
    y1 = np.ceil(sy.max(1)).astype(np.int64)
    x0c, y0c = np.clip(x0, 0, w), np.clip(y0, 0, h)
    x1c, y1c = np.clip(x1, 0, w), np.clip(y1, 0, h)
    span = np.maximum(x1c - x0c, y1c - y0c)
    area = (sx[:, 1] - sx[:, 0]) * (sy[:, 2] - sy[:, 0]) - (sx[:, 2] - sx[:, 0]) * (sy[:, 1] - sy[:, 0])
    ok = (span > 0) & (np.abs(area) > 1e-12)
    for k_exp in range(0, 14):
        k = 1 << k_exp
        lo = 0 if k_exp == 0 else (1 << (k_exp - 1))
        sel = np.nonzero(ok & (span > lo) & (span <= k))[0]
        if len(sel) == 0:
            continue
        g = np.arange(k)
        ox, oy = np.meshgrid(g, g, indexing="xy")
        ox, oy = ox.ravel(), oy.ravel()
        per = max(1, chunk // (k * k))
        for s in range(0, len(sel), per):
            t = sel[s:s + per]
            px = (x0c[t][:, None] + ox[None, :]).astype(np.float64)
            py = (y0c[t][:, None] + oy[None, :]).astype(np.float64)
            inside_img = (px < x1c[t][:, None]) & (py < y1c[t][:, None])
            cx, cy = px + 0.5, py + 0.5
            ax, ay = sx[t, 0][:, None], sy[t, 0][:, None]
            bx, by = sx[t, 1][:, None], sy[t, 1][:, None]
            qx, qy = sx[t, 2][:, None], sy[t, 2][:, None]
            a = area[t][:, None]
            w0 = ((bx - cx) * (qy - cy) - (qx - cx) * (by - cy)) / a
            w1 = ((qx - cx) * (ay - cy) - (ax - cx) * (qy - cy)) / a
            w2 = 1.0 - w0 - w1
            eps = -1e-9
            m = inside_img & (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
            if not m.any():
                continue
            zz = w0 * z[t, 0][:, None] + w1 * z[t, 1][:, None] + w2 * z[t, 2][:, None]
            rows, cols = np.nonzero(m)
            pix = (py[rows, cols].astype(np.int64) * w + px[rows, cols].astype(np.int64))
            yield pix, zz[rows, cols], t[rows]


def render(meshes: list[Mesh], camera: Camera, size=(1600, 1000), ssaa: int = 2,
           background=(0.965, 0.968, 0.975), title: str | None = None, caption: str | None = None) -> Image.Image:
    """Render meshes to a PIL image (RGB)."""
    W, H = size[0] * ssaa, size[1] * ssaa
    right, up, d = camera.basis()
    lo, hi = camera.bounds if camera.bounds is not None else _bbox_of(meshes)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    cu, cv = corners @ right, corners @ up
    top_pad = 0.10 if title else 0.0
    bottom_pad = 0.07 if caption else 0.0
    usable_w = W * (1 - 2 * camera.margin)
    usable_h = H * (1 - 2 * camera.margin - top_pad - bottom_pad)
    scale = min(usable_w / max(np.ptp(cu), 1e-9), usable_h / max(np.ptp(cv), 1e-9))
    u_mid, v_mid = (cu.max() + cu.min()) / 2, (cv.max() + cv.min()) / 2
    y_mid = H * (camera.margin + top_pad) + usable_h / 2

    def project(p):
        return (W / 2 + (p @ right - u_mid) * scale, y_mid - (p @ up - v_mid) * scale, p @ d)

    opaque = [m for m in meshes if m.look.opacity >= 0.999]
    clear = [m for m in meshes if m.look.opacity < 0.999]

    # light: key from upper left of the viewer, fill from the right, ambient
    key = -d + 0.9 * up - 0.6 * right
    key /= np.linalg.norm(key)
    fill = -d + 0.2 * up + 0.9 * right
    fill /= np.linalg.norm(fill)

    def tri_data(group):
        if not group:
            return None
        sx, sy, z, col, nrm, pid, alpha = [], [], [], [], [], [], []
        for i, m in enumerate(group):
            tv = m.vertices[m.faces]                       # (M,3,3)
            n = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
            ln = np.linalg.norm(n, axis=1)
            keep = ln > 1e-12
            tv, n = tv[keep], n[keep] / ln[keep][:, None]
            n = np.where((n @ d)[:, None] > 0, -n, n)       # two-sided: face the camera
            px, py, pz = project(tv.reshape(-1, 3))
            sx.append(px.reshape(-1, 3)); sy.append(py.reshape(-1, 3)); z.append(pz.reshape(-1, 3))
            base = np.array(m.look.colour)
            diff = 0.30 + 0.62 * np.clip(n @ key, 0, 1) + 0.16 * np.clip(n @ fill, 0, 1)
            half = key - d
            half /= np.linalg.norm(half)
            spec_k = 0.10 + 0.35 * m.look.metallic * (1 - m.look.roughness)
            spec = spec_k * np.clip(n @ half, 0, 1) ** (8 + 60 * (1 - m.look.roughness))
            c = np.clip(base[None, :] * diff[:, None] + spec[:, None], 0, 1)
            col.append(c); nrm.append(n); pid.append(np.full(len(n), i)); alpha.append(np.full(len(n), m.look.opacity))
        return (np.vstack(sx), np.vstack(sy), np.vstack(z), np.vstack(col), np.vstack(nrm),
                np.concatenate(pid), np.concatenate(alpha))

    img = np.empty((H * W, 3))
    img[:] = background
    zbuf = np.full(H * W, np.inf)
    tri_id = np.full(H * W, -1, dtype=np.int64)
    od = tri_data(opaque)
    if od is not None:
        sx, sy, z, col, nrm, pid, _ = od
        for pix, zz, t in _fragments(sx, sy, z, W, H):
            order = np.lexsort((zz, pix))
            pix, zz, t = pix[order], zz[order], t[order]
            first = np.ones(len(pix), bool)
            first[1:] = pix[1:] != pix[:-1]
            pix, zz, t = pix[first], zz[first], t[first]
            closer = zz < zbuf[pix]
            zbuf[pix[closer]] = zz[closer]
            tri_id[pix[closer]] = t[closer]
        hit = tri_id >= 0
        img[hit] = col[tri_id[hit]]
        # outline pass: part boundaries, depth steps and creases
        pbuf = np.full(H * W, -1, dtype=np.int64)
        pbuf[hit] = pid[tri_id[hit]]
        nbuf = np.zeros((H * W, 3))
        nbuf[hit] = nrm[tri_id[hit]]
        P, Z, N = pbuf.reshape(H, W), zbuf.reshape(H, W), nbuf.reshape(H, W, 3)
        Zf = np.where(np.isfinite(Z), Z, 1e12)
        edge = np.zeros((H, W), bool)
        depth_step = 2.5 / scale + 0.004 * (np.nanmax(np.where(np.isfinite(Z), Z, np.nan)) -
                                             np.nanmin(np.where(np.isfinite(Z), Z, np.nan)) if hit.any() else 0)
        for dy, dx in ((0, 1), (1, 0)):
            a_p, b_p = P[: H - dy, : W - dx], P[dy:, dx:]
            a_z, b_z = Zf[: H - dy, : W - dx], Zf[dy:, dx:]
            a_n, b_n = N[: H - dy, : W - dx], N[dy:, dx:]
            both = (a_p >= 0) & (b_p >= 0)
            e = (a_p != b_p) | (both & ((np.abs(a_z - b_z) > depth_step) | ((a_n * b_n).sum(-1) < 0.82)))
            edge[: H - dy, : W - dx] |= e
            edge[dy:, dx:] |= e
        I = img.reshape(H, W, 3)
        line_w = 0.35
        I[edge] = I[edge] * line_w + np.array([0.13, 0.14, 0.16]) * (1 - line_w)
        img = I.reshape(-1, 3)

    # transparent pass: weighted blended order-independent transparency over the opaque image
    cd = tri_data(clear)
    if cd is not None:
        sx, sy, z, col, _, _, alpha = cd
        acc = np.zeros((H * W, 3))
        wsum = np.zeros(H * W)
        reveal = np.ones(H * W)
        for pix, zz, t in _fragments(sx, sy, z, W, H):
            vis = zz < zbuf[pix]
            pix, t = pix[vis], t[vis]
            a = alpha[t]
            np.add.at(acc, pix, col[t] * a[:, None])
            np.add.at(wsum, pix, a)
            np.multiply.at(reveal, pix, 1 - a)
        covered = wsum > 0
        mean = np.zeros_like(acc)
        mean[covered] = acc[covered] / wsum[covered][:, None]
        img[covered] = img[covered] * reveal[covered][:, None] + mean[covered] * (1 - reveal[covered][:, None])

    rgb = (np.clip(img.reshape(H, W, 3), 0, 1) * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    draw = ImageDraw.Draw(im)

    # outlined boxes (envelopes): 12 edges, depth tested against the opaque scene
    for m in meshes:
        if not m.outline:
            continue
        lo_b, hi_b = m.vertices.min(0), m.vertices.max(0)
        c = [np.array([x, y, z]) for x in (lo_b[0], hi_b[0]) for y in (lo_b[1], hi_b[1]) for z in (lo_b[2], hi_b[2])]
        edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if bin(a ^ b).count("1") == 1]
        colour = tuple(int(v * 255 * 0.75) for v in m.look.colour)
        for a, b in edges:
            n = 400
            pts = c[a][None, :] + (c[b] - c[a])[None, :] * np.linspace(0, 1, n)[:, None]
            px, py, pz = project(pts)
            ix, iy = px.astype(int), py.astype(int)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            vis = np.zeros(n, bool)
            vis[ok] = pz[ok] <= zbuf[iy[ok] * W + ix[ok]] + 1e-6
            for s in range(n - 1):
                if vis[s] and vis[s + 1]:
                    draw.line([(px[s], py[s]), (px[s + 1], py[s + 1])], fill=colour, width=max(1, ssaa))

    im = im.resize(size, Image.LANCZOS) if ssaa > 1 else im
    draw = ImageDraw.Draw(im)
    font = _font(max(12, size[1] // 62))
    placed: list[tuple] = []
    labels = []
    for m in meshes:
        if not m.label:
            continue
        lo_b, hi_b = m.vertices.min(0), m.vertices.max(0)
        anchor = np.array([(lo_b[0] + hi_b[0]) / 2, (lo_b[1] + hi_b[1]) / 2, hi_b[2]])
        px, py, _ = project(anchor[None, :])
        labels.append((py[0] / ssaa, px[0] / ssaa, m.label))
    th = font.size
    for y, x, text in sorted(labels, reverse=True):          # lowest on screen first, push the others up
        tw = draw.textlength(text, font=font)
        box = [x - tw / 2 - 4, y - th - 8, x + tw / 2 + 4, y - 2]
        for _ in range(40):
            hit = [b for b in placed if box[0] < b[2] + 2 and box[2] > b[0] - 2 and box[1] < b[3] + 2 and box[3] > b[1] - 2]
            if not hit:
                break
            shift = box[3] - min(b[1] for b in hit) + 3
            box[1] -= shift
            box[3] -= shift
        if abs(box[3] - (y - 2)) > 1:
            draw.line([(x, y - 2), (x, box[3])], fill=(90, 110, 140), width=1)
        placed.append(tuple(box))
        draw.rounded_rectangle(box, radius=3, fill=(255, 255, 255), outline=(90, 110, 140))
        draw.text((box[0] + 4, box[1] + 2), text, fill=(25, 40, 70), font=font)
    if title:
        draw.text((size[0] * camera.margin, size[1] * 0.025), title, fill=(30, 32, 36), font=_font(max(16, size[1] // 34)))
    if caption:
        draw.text((size[0] * camera.margin, size[1] * (1 - 0.055)), caption, fill=(70, 74, 80),
                  font=_font(max(12, size[1] // 58)))
    return im


def _font(px: int):
    try:
        return ImageFont.load_default(size=px)
    except TypeError:          # Pillow < 10.1
        return ImageFont.load_default()


def sheet(images: list[Image.Image], cols: int = 2, background=(246, 247, 249)) -> Image.Image:
    rows = math.ceil(len(images) / cols)
    w, h = images[0].size
    out = Image.new("RGB", (w * min(cols, len(images)), h * rows), background)
    for i, im in enumerate(images):
        out.paste(im, ((i % cols) * w, (i // cols) * h))
    return out


# ------------------------------------------------------------------------------------------------
# GLB export (trimesh; glTF 2.0 is metres and Y up, Blender's importer converts back to Z up)
# ------------------------------------------------------------------------------------------------

MM_ZUP_TO_GLTF = np.array([[0.001, 0, 0, 0], [0, 0, 0.001, 0], [0, -0.001, 0, 0], [0, 0, 0, 1]])


def write_glb(meshes: list[Mesh], path: Path) -> None:
    import trimesh
    from trimesh.visual.material import PBRMaterial
    from trimesh.visual.texture import TextureVisuals

    scene = trimesh.Scene()
    for m in meshes:
        look = m.look
        mat = PBRMaterial(name=f"{look.material} | {look.finish}",
                          baseColorFactor=[*look.colour, look.opacity],
                          metallicFactor=look.metallic, roughnessFactor=look.roughness,
                          alphaMode="BLEND" if look.opacity < 0.999 else "OPAQUE", doubleSided=True)
        tm = trimesh.Trimesh(vertices=m.vertices, faces=m.faces, process=False,
                             visual=TextureVisuals(material=mat))
        tm.metadata["name"] = m.name
        scene.add_geometry(tm, node_name=m.name, geom_name=m.name,
                           metadata={"material": look.material, "colour": look.colour, "finish": look.finish})
    scene.apply_transform(MM_ZUP_TO_GLTF)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(scene.export(file_type="glb"))


# ------------------------------------------------------------------------------------------------
# CLI helpers
# ------------------------------------------------------------------------------------------------


def _unit_for(path: Path, unit: str | None) -> str:
    if unit:
        return unit
    meta = None
    for parent in Path(path).resolve().parents:
        if (parent / "unit.yaml").exists():
            meta = yaml.safe_load((parent / "unit.yaml").read_text())
            break
    return (meta or {}).get("id") or Path(path).stem


def _views_sheet(meshes, views, title, caption, size):
    bounds = _bbox_of(meshes)
    ims = [render(meshes, Camera.named(v, bounds), size=size, title=f"{title} · {v}" if title else v) for v in views]
    out = ims[0] if len(ims) == 1 else sheet(ims, cols=2)
    if caption:
        bar = Image.new("RGB", (out.size[0], 44), (246, 247, 249))
        ImageDraw.Draw(bar).text((16, 12), caption, fill=(60, 64, 70), font=_font(18))
        full = Image.new("RGB", (out.size[0], out.size[1] + 44))
        full.paste(out, (0, 0))
        full.paste(bar, (0, out.size[1]))
        out = full
    return out


def _stats_caption(parts) -> str:
    vol, (lo, hi) = shape_stats(parts)
    size = " x ".join(f"{b - a:.1f}" for a, b in zip(lo, hi))
    return f"{len(parts)} parts · bbox {size} mm · volume {vol / 1000:.1f} cm3"


def cmd_part(a) -> int:
    path = Path(a.step)
    unit = _unit_for(path, a.unit)
    parts = read_step(path)
    meshes = meshes_from_parts(parts, unit, Materials())
    views = a.views.split(",")
    out = Path(a.output or path.with_suffix(".png"))
    _views_sheet(meshes, views, a.title or f"{unit} · {path.name}", _stats_caption(parts), (a.width, a.height)).save(out)
    print(f"wrote {out}")
    return 0


def _git_step(ref: str, rel: str, tmp: Path) -> Path | None:
    if ref == "WORKTREE":
        p = ROOT / rel
        return p if p.exists() else None
    try:
        blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{rel}"], check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return None
    out = tmp / f"{ref.replace('/', '_')}_{Path(rel).name}"
    out.write_bytes(blob)
    return out


def cmd_diff(a) -> int:
    rel = str(Path(a.step).resolve().relative_to(ROOT)) if Path(a.step).exists() else a.step
    unit = _unit_for(ROOT / rel, a.unit)
    mats = Materials()
    with tempfile.TemporaryDirectory() as td:
        sides = []
        for label, ref in (("before", a.before), ("after", a.after)):
            p = _git_step(ref, rel, Path(td))
            if p is None:
                sides.append((label, ref, [], []))
                continue
            parts = read_step(p)
            sides.append((label, ref, parts, meshes_from_parts(parts, unit, mats)))
        all_meshes = [m for s in sides for m in s[3]]
        bounds = _bbox_of(all_meshes)
        ims = []
        for view in a.views.split(","):
            for label, ref, parts, meshes in sides:
                cap = _stats_caption(parts) if parts else "file absent at this ref"
                ims.append(render(meshes, Camera.named(view, bounds), size=(a.width, a.height),
                                  title=f"{label}: {ref} · {view}", caption=cap))
    out = Path(a.output or f"{Path(rel).stem}_diff.png")
    sheet(ims, cols=2).save(out)
    print(f"wrote {out}")
    return 0


def _axis_matrix(axis: str, value: float, pivot) -> np.ndarray:
    if axis in ("x", "y", "z"):
        pos = [0.0, 0.0, 0.0]
        pos["xyz".index(axis)] = value
        return transform(pos)
    rot = [0.0, 0.0, 0.0]
    rot["xyz".index(axis[1])] = value
    p = np.array(pivot, float)
    return transform(p) @ transform((0, 0, 0), rot) @ transform(-p)


def _collide(moving: list[Part], static: list[Part]) -> float:
    """Interference volume (mm³) between two part sets (OpenCascade boolean common)."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopoDS import TopoDS_Compound

    def compound(parts):
        b, c = BRep_Builder(), TopoDS_Compound()
        b.MakeCompound(c)
        for p in parts:
            b.Add(c, p.shape)
        return c
    if not moving or not static:
        return 0.0
    common = BRepAlgoAPI_Common(compound(moving), compound(static))
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(common.Shape(), g)
    return abs(g.Mass())


def _load_script(spec: str):
    file, func = spec.rsplit(":", 1)
    mod_spec = importlib.util.spec_from_file_location(Path(file).stem, file)
    mod = importlib.util.module_from_spec(mod_spec)
    sys.path.insert(0, str(Path(file).resolve().parent))
    mod_spec.loader.exec_module(mod)
    return getattr(mod, func)


def _parts_from_object(obj, name="part") -> list[Part]:
    """Parts from what a CadQuery script returns."""
    import cadquery as cq
    if isinstance(obj, cq.Assembly):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.step"
            (obj.export if hasattr(obj, "export") else obj.save)(str(p))
            return read_step(p)
    if isinstance(obj, cq.Workplane):
        return [Part(name=f"{name}_{i}" if i else name, shape=s.wrapped) for i, s in enumerate(obj.vals())
                if hasattr(s, "wrapped")]
    if isinstance(obj, cq.Shape):
        return [Part(name=name, shape=obj.wrapped)]
    if isinstance(obj, (list, tuple)):
        out = []
        for item in obj:
            n, s = item if isinstance(item, tuple) else (name, item)
            out += _parts_from_object(s, n)
        return out
    raise TypeError(f"cannot render {type(obj)}")


def cmd_gif(a) -> int:
    lo_v, hi_v = a.range
    values = list(np.linspace(lo_v, hi_v, a.frames))
    if a.pingpong:
        values += values[-2:0:-1]
    mats = Materials()
    frames_meshes, captions = [], []
    if a.script:
        func = _load_script(a.script)
        unit = a.unit or "script"
        for v in values:
            parts = _parts_from_object(func(**{a.param: float(v)}))
            frames_meshes.append(meshes_from_parts(parts, unit, mats))
            captions.append(f"{a.param} = {v:.2f} · {_stats_caption(parts)}")
        label = a.title or f"{unit} · {Path(a.script.split(':')[0]).name} · {a.param} sweep"
    else:
        paths = [Path(x) for x in a.step]
        path = paths[0]
        unit = _unit_for(path, a.unit)
        parts = []
        for pth in paths:
            sub = read_step(pth)
            if len(paths) > 1:            # several files: names become <UNIT>:<part> so patterns can pick a file
                u = _unit_for(pth, None)
                for q in sub:
                    q.name = f"{u}:{q.name}"
            parts += sub
        drop = [x.strip() for x in (a.exclude or "").split(",") if x.strip()]
        parts = [p for p in parts if not any(fnmatch.fnmatchcase(p.name, pat) for pat in drop)]
        patterns = [x.strip() for x in a.move.split(",") if x.strip()]
        moving = [p for p in parts if any(fnmatch.fnmatchcase(p.name, pat) for pat in patterns)]
        static = [p for p in parts if p not in moving]
        if not moving:
            print(f"no part matches '{a.move}'; parts: {', '.join(p.name for p in parts)}", file=sys.stderr)
            return 2
        def to_meshes(group):
            out = []
            for q in group:
                u, n = q.name.split(":", 1) if len(paths) > 1 else (unit, q.name)
                ms = meshes_from_parts([Part(n, q.shape, q.colour)], u, mats)
                out += ms
            return out
        static_meshes = to_meshes(static)
        base_moving = to_meshes(moving)
        pivot = a.pivot or [0, 0, 0]
        hits = 0
        for v in values:
            m = _axis_matrix(a.axis, float(v), pivot)
            moved = [Mesh(name=b.name, vertices=apply(m, b.vertices), faces=b.faces, look=b.look) for b in base_moving]
            cap = f"{a.axis} = {v:+.2f} {'deg' if a.axis.startswith('r') else 'mm'}"
            if a.collide:
                vol = _collide([Part(p.name, move_shape(p.shape, m)) for p in moving], static)
                if vol > a.collide_min:
                    hits += 1
                    for mm in moved:
                        mm.look = Look(material="collision", colour=(0.86, 0.15, 0.15), source="collision")
                    cap += f" · COLLISION {vol:.1f} mm3"
                else:
                    cap += " · clear"
            frames_meshes.append(static_meshes + moved)
            captions.append(cap)
        label = a.title or f"{' + '.join(x.name for x in paths)} · {a.move} along {a.axis}"
        if a.collide:
            print(f"collision frames: {hits} of {len(values)}")
    bounds = _bbox_of([m for f in frames_meshes for m in f])
    cam = Camera.named(a.view, bounds)
    ims = [render(f, cam, size=(a.width, a.height), title=label, caption=c) for f, c in zip(frames_meshes, captions)]
    out = Path(a.output or "motion.gif")
    ims = [im.convert("P", palette=Image.ADAPTIVE, colors=255) for im in ims]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 / a.fps), loop=0, optimize=False)
    print(f"wrote {out} ({len(ims)} frames)")
    return 0


def cmd_glb(a) -> int:
    path = Path(a.step)
    unit = _unit_for(path, a.unit)
    meshes = meshes_from_parts(read_step(path), unit, Materials())
    out = Path(a.output or path.with_suffix(".glb"))
    write_glb(meshes, out)
    print(f"wrote {out} ({len(meshes)} meshes)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, views):
        p.add_argument("--unit", help="unit ID for materials.yaml lookups (default: nearest unit.yaml)")
        p.add_argument("--views", default=views, help=f"comma list of {', '.join(VIEWS)}")
        p.add_argument("--width", type=int, default=1200)
        p.add_argument("--height", type=int, default=800)
        p.add_argument("--title")
        p.add_argument("-o", "--output")

    p = sub.add_parser("part", help="views of a part STEP")
    p.add_argument("step")
    common(p, "iso")
    p.set_defaults(fn=cmd_part)
    p = sub.add_parser("assembly", help="views of an assembly STEP")
    p.add_argument("step")
    common(p, "iso,front,right,top")
    p.set_defaults(fn=cmd_part)
    p = sub.add_parser("diff", help="before/after of one STEP between two git refs")
    p.add_argument("step", help="repo-relative path of the STEP")
    p.add_argument("--before", required=True, help="git ref, e.g. origin/main or a sha")
    p.add_argument("--after", default="WORKTREE", help="git ref or WORKTREE (default)")
    common(p, "iso")
    p.set_defaults(fn=cmd_diff)
    p = sub.add_parser("gif", help="motion GIF: placement sweep of parts, or a CadQuery parameter sweep")
    p.add_argument("step", nargs="*", help="one or more STEP files in one frame (names become <UNIT>:<part> for several)")
    p.add_argument("--move", help="comma-separated fnmatch patterns of the moving part names (placement sweep)")
    p.add_argument("--exclude", help="comma-separated patterns of parts to leave out (reference copies)")
    p.add_argument("--axis", default="x", choices=["x", "y", "z", "rx", "ry", "rz"])
    p.add_argument("--pivot", type=float, nargs=3, help="rotation pivot (mm, STEP frame)")
    p.add_argument("--script", help="path/to/module.py:function for a parameter sweep")
    p.add_argument("--param", help="keyword argument swept in the script function")
    p.add_argument("--range", type=float, nargs=2, required=True, metavar=("FROM", "TO"))
    p.add_argument("--frames", type=int, default=16)
    p.add_argument("--fps", type=float, default=8)
    p.add_argument("--pingpong", action="store_true", help="play forward then back")
    p.add_argument("--collide", action="store_true", help="colour moving parts red in frames where they interfere")
    p.add_argument("--collide-min", type=float, default=0.01, help="interference threshold, mm³")
    p.add_argument("--view", default="iso", choices=list(VIEWS))
    p.add_argument("--unit")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--height", type=int, default=600)
    p.add_argument("--title")
    p.add_argument("-o", "--output")
    p.set_defaults(fn=cmd_gif)
    p = sub.add_parser("glb", help="Blender-ready GLB with materials")
    p.add_argument("step")
    p.add_argument("--unit")
    p.add_argument("-o", "--output")
    p.set_defaults(fn=cmd_glb)

    a = ap.parse_args(argv)
    if a.cmd == "gif" and not a.script and not (a.step and a.move):
        ap.error("gif needs <step> --move PATTERN, or --script FILE:FUNC --param NAME")
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
