"""
An Assetto Corsa Competizione track as a 3DHeat course, from its racing line
(`ailine.py`): the road as a surface between the track's edges along the
line, banked as the ground's normal says, the racing line itself, and the
line across the road where the game's line starts (its lap's start, where the
game's lap position is 0).

The track's own 3D models are in the game's Unreal archive, whose index is
encrypted. With the archive's key (`scenery.py`) they are read from there and
replace the road strip; without one this is the shape the plain files give:
the road's outline, height and banking, not its kerbs, walls or buildings.

Everything is in the game's own world frame (metres, Y up) - the frame the
shared memory's positions are in - so a recorded lap lies on it as it is.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import __version__, ailine
from .data import TRACK_BY_KEY, track_key
from .install import cache_folder

COLOUR = {
    "ground:road": (0.32, 0.33, 0.35, 1.0),
    "line:racing": (0.95, 0.75, 0.10, 1.0),
    "marker:start-finish": (1.0, 1.0, 1.0, 1.0),
}
#: Points closer than this at the ends make the line a loop.
LOOP_GAP = 25.0


@dataclass
class Track:
    key: str
    folder: Path

    @property
    def line_file(self) -> Path:
        return self.folder / "fastlane.ai"

    @property
    def title(self) -> str:
        info = TRACK_BY_KEY.get(self.key)
        return info.name if info else self.key.replace("_", " ").title()

    def sources(self) -> list[Path]:
        return [self.line_file]


def all_tracks(install: Path) -> list[Track]:
    root = cache_folder(install)
    if not root.is_dir():
        return []
    return [Track(p.name.lower(), p) for p in sorted(root.iterdir()) if (p / "fastlane.ai").is_file()]


def find_track(install: Path, name: str) -> Track | None:
    key = track_key(name)
    return next((t for t in all_tracks(install) if t.key == key), None)


def _strip(left: np.ndarray, right: np.ndarray, loop: bool) -> tuple[np.ndarray, np.ndarray]:
    """Triangles between two edges of equal length, wound to face up (Y)."""
    n = len(left)
    pos = np.concatenate([left, right])
    i = np.arange(n - 1 + (1 if loop else 0))
    j = (i + 1) % n
    tris = np.concatenate([np.c_[i, j, n + i], np.c_[j, n + j, n + i]])
    # Face up: flip when the first triangle's normal points down.
    a, b, c = pos[tris[0]]
    if np.cross(b - a, c - a)[1] < 0:
        tris = tris[:, [0, 2, 1]]
    return pos, tris


def build(track: Track) -> tuple[list, dict]:
    from heat3d_ext_ac import glb

    line = ailine.read(track.line_file)
    gap = float(np.linalg.norm(line.positions[0] - line.positions[-1]))
    loop = gap < LOOP_GAP
    parts = []
    edges = line.edges(1)
    if edges is not None:
        pos, tris = _strip(edges[0], edges[1], loop)
        parts.append(glb.Part("ground:road", pos, tris, COLOUR["ground:road"]))
    verts, tris = glb.ribbon(np.concatenate([line.positions, line.positions[:1]]) if loop else line.positions, 0.6, lift=0.06)
    parts.append(glb.Part("line:racing", verts, tris, COLOUR["line:racing"]))
    info: dict = {
        "format": "heat3d-ac-track",
        "version": 1,
        "game": "assetto-corsa-competizione",
        "track": track.key,
        "layout": "",
        "name": track.title,
        "extractor": __version__,
        "source": "racing line (AC2/Content/Cache/<track>/fastlane.ai)",
        "lineLength": round(line.length, 1),
        "loop": loop,
    }
    meta = TRACK_BY_KEY.get(track.key)
    if meta:
        info.update({"length": meta.length, "country": meta.country, "year": meta.year})
    else:
        info["length"] = round(line.length, 1)
    doc = {k: [round(float(v), 3) for v in a] for k, a in (("x", line.positions[:, 0]), ("y", line.positions[:, 1]),
                                                          ("z", line.positions[:, 2]), ("distance", line.distance))}
    for k in ("sideLeft", "sideRight", "sideLeft2", "sideRight2", "radius", "camber", "grade"):
        if k in line.extra:
            doc[k] = [round(float(v), 3) for v in line.extra[k]]
    info["racingLine"] = doc
    if edges is not None:
        left, right = edges[0][0], edges[1][0]
        info["timing"] = [{"index": 0, "left": [round(float(v), 3) for v in left], "right": [round(float(v), 3) for v in right],
                           "note": "where the game's line starts"}]
        verts, tris = glb.ribbon(np.array([left, right]), 1.0, lift=0.08)
        parts.append(glb.Part("marker:start-finish", verts, tris, COLOUR["marker:start-finish"]))
    info["parts"] = {p.name: int(len(p.triangles)) for p in parts}
    return parts, info


def write(track: Track, out_dir: Path, log=print, *, install: Path | None = None, key: bytes | None = None,
          scenery_on: bool = True) -> list[Path]:
    """
    `<track>.glb` and `<track>.course.json` in `out_dir`. With the archive's
    key (`scenery.find_key`) the track's own scenery from the game's archive
    joins the road and the racing line (`scenery.py`).
    """
    from . import glbscene

    parts, info = build(track)
    images: list = []
    kinds: list = []
    if scenery_on and install is not None and key is not None:
        from . import scenery

        packages = scenery.open_packages(install, key)
        s_parts, images, kinds, report = scenery.build(packages, track.key, log=log)
        if s_parts or kinds:
            # The game's own road is there: the line's road strip would lie in it.
            parts = [p for p in parts if p.name != "ground:road"] + s_parts
            info["source"] += "; scenery from the game's archive (AC2-WindowsNoEditor.pak, /Game/Maps/" + track.key + ")"
            info["scenery"] = report.as_dict()
    elif scenery_on and install is not None:
        info["scenery"] = {"note": "no archive key: the racing line's road only (see `heat3d-acc-maps key --help`)"}
    out_dir.mkdir(parents=True, exist_ok=True)
    model = out_dir / f"{track.key}.glb"
    info["parts"] = {}
    for p in parts:
        info["parts"][p.name] = info["parts"].get(p.name, 0) + int(len(p.triangles))
    size = glbscene.write(model, parts, images=images, kinds=kinds,
                          extras={"game": "assetto-corsa-competizione", "track": track.key, "layout": "", "name": track.title,
                                  "extractor": __version__})
    card = out_dir / f"{track.key}.course.json"
    card.write_text(json.dumps(info, separators=(",", ":")), encoding="utf-8")
    log(f"wrote {model.name} ({size} bytes) and {card.name}")
    return [model, card]
