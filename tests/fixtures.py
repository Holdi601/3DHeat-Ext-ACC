"""A tiny made-up ACC install (two tracks' racing lines, an archive's closing record) and Assetto Corsa cars. No game data."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from heat3d_ext_ac import kn5

from .kn5_car import car_nodes


def ai_v8(n: int = 200, radius: float = 300.0, *, left: float = 6.0, right: float = 4.0, loop: bool = True) -> bytes:
    """A racing line as ACC writes it (version 8): float64 points, then 20 float32 values a point, then a grid."""
    out = bytearray(struct.pack("<4i", 8, n, 0, 0))
    span = 2 * math.pi if loop else math.pi
    pts = []
    dist = 0.0
    for i in range(n):
        a = span * i / n
        p = (radius * math.cos(a), 5.0 + 2.0 * math.sin(a), radius * math.sin(a))
        if pts:
            dist += math.dist(p, pts[-1])
        pts.append(p)
        out += struct.pack("<4di", *p, dist, i)
    out += struct.pack("<i", n)
    for i in range(n):
        a = span * i / n
        fwd = (-math.sin(a), 0.0, math.cos(a))
        out += struct.pack("<20f", 0, 0, 0, 0, radius, left, right, left + 1, right + 1, 0.0, 1.0, 0.0, 1.0, 0.0,
                           radius * span / n, *fwd, 0.0, 0.0)
    out += struct.pack("<i", 1) + bytes(64)  # the lookup grid, not read
    return bytes(out)


def pak_tail(encrypted: bool) -> bytes:
    """An Unreal pak's closing record, version 11."""
    return bytes(16) + bytes([1 if encrypted else 0]) + struct.pack("<Iiqq", 0x5A6F12E1, 11, 0, 0) + bytes(20) + b"Zlib" + bytes(156)


def make_acc(root: Path) -> Path:
    install = root / "Assetto Corsa Competizione"
    for track in ("monza", "spa"):
        f = install / "AC2" / "Content" / "Cache" / track / "fastlane.ai"
        f.parent.mkdir(parents=True)
        f.write_bytes(ai_v8(radius=300.0 if track == "monza" else 500.0))
    paks = install / "AC2" / "Content" / "Paks"
    paks.mkdir(parents=True)
    (paks / "AC2-WindowsNoEditor.pak").write_bytes(b"\0" * 64 + pak_tail(True))
    (install / "acc.exe").write_bytes(b"MZ")
    return install


def make_ac_car(install: Path, folder: str, model: str, *, lods_ini: bool = False) -> None:
    """An Assetto Corsa car whose models are named without the folder's `ks_` (as the game's own are)."""
    d = install / "content" / "cars" / folder
    (d / "ui").mkdir(parents=True)
    kn5.write(d / f"{model}.kn5", car_nodes(12))
    kn5.write(d / f"{model}_lod_B.kn5", car_nodes(6))
    (d / "collider.kn5").write_bytes(b"\0" * 8)
    if lods_ini:
        (d / "lods.ini").write_text(f"[LOD_0]\nFILE={model}.kn5\nOUT=20\n[LOD_1]\nFILE={model}_lod_B.kn5\nOUT=500\n", encoding="utf-8")
    (d / "ui" / "ui_car.json").write_text(json.dumps({"name": folder, "brand": "Test"}), encoding="utf-8")


def make_ac(root: Path) -> Path:
    install = root / "assettocorsa"
    make_ac_car(install, "ks_mercedes_amg_gt3", "mercedes_amg_gt3")
    make_ac_car(install, "ks_porsche_911_gt3_r_2016", "porsche_911_gt3_r", lods_ini=True)
    (install / "content" / "cars" / "ks_ferrari_488_gt3").mkdir(parents=True)  # a car not owned: an empty folder
    (install / "content" / "tracks").mkdir(parents=True)
    return install
