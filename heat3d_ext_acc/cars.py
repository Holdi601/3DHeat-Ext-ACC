"""
The car file (`.h3dcars`) for Assetto Corsa Competizione.

ACC's own car models are in its Unreal archive, whose index is encrypted, so
each car's shape comes from the first Assetto Corsa when that is installed:
the very same car where Assetto Corsa has it, else its nearest counterpart
(`data.CARS` names them, best first). The car keeps ACC's name for itself -
the shared memory's `carModel` as its key, the broadcasting interface's car
number as its ordinal - and the entry says which Assetto Corsa car gave the
shape and whether it is the same car (`"shape": {"from": ..., "match": "same"
| "near"}`). Sizes are the stand-in's own, at true scale.

The file format is the first game's tool's (`heat3d_ext_ac.cars`): version 3
with textures - each stand-in in its own default skin, as that tool dresses an
Assetto Corsa car (its base colour, normal and roughness maps, alpha modes,
texture coordinates) - when the installed tool can (heat3d-ext-ac 0.6.0 and
later), else version 2 in flat colours.
"""

from __future__ import annotations

import gzip
import json
import struct
from pathlib import Path

from heat3d_ext_ac import cars as ac_cars
from heat3d_ext_ac import kn5

from . import __version__
from .data import CARS, CarInfo

GAME = "assetto-corsa-competizione"


def ac_shape(car: ac_cars.Car):
    """An Assetto Corsa car's shape (every level of detail), or None and why not."""
    why = "no model file"
    levels = []
    files = car.lod_files()
    if not files:
        # No lods.ini and no `<folder>.kn5`: the game's own cars name their models without the folder's
        # `ks_` (`mercedes_amg_gt3.kn5`, `..._lod_B.kn5` ...); the largest is the finest.
        found = [p for p in car.folder.glob("*.kn5") if "collider" not in p.name.lower()]
        files = [(p, None) for p in sorted(found, key=lambda p: p.stat().st_size, reverse=True)]
    for f, distance in files:
        if not kn5.is_plain(f):
            why = f"{f.name} is not a plain model file"
            continue
        try:
            levels.append((kn5.read(f, keep=True), distance))
        except kn5.Unreadable as e:
            why = f"{f.name}: {e}"
    s = None
    while levels and s is None:
        s = ac_cars.shape(levels)
        if s is None:
            why = "no model file with four wheel nodes"
            levels = levels[1:]
    return s, why


def can_texture() -> bool:
    """Whether the installed Assetto Corsa tool writes textured car files (version 3)."""
    return hasattr(ac_cars, "write_file") and hasattr(ac_cars, "dress")


def build(ac_install: Path | None, out: Path, *, only: list[str] | None = None, textures: bool = True, log=print) -> dict:
    """Every ACC car with a stand-in found into one car file (textured where the Assetto Corsa tool can);
    counts, and the cars left out with why."""
    textures = textures and can_texture()
    found = {c.id: c for c in ac_cars.all_cars(ac_install)} if ac_install else {}
    images: list[list[dict]] = []
    shapes: dict[str, object] = {}
    reasons: dict[str, str] = {}
    entries, blobs, skipped = [], [], {}
    for info in CARS:
        if only and info.key not in only:
            continue
        chosen = None
        for folder in info.stand_ins:
            if folder not in shapes:
                car = found.get(folder)
                if car is None:
                    shapes[folder], reasons[folder] = None, "not installed"
                else:
                    shapes[folder], reasons[folder] = ac_shape(car)
                    if textures and shapes[folder] is not None:
                        # The stand-in in its own default skin; its model files' bytes are not needed after.
                        ac_cars.dress(car, shapes[folder], log)
                        shapes[folder].sources = []
            if shapes[folder] is not None:
                chosen = folder
                break
        if chosen is None:
            skipped[info.key] = "no stand-in: " + ", ".join(f"{f} ({reasons.get(f)})" for f in info.stand_ins)
            log(f"  {info.key}: skipped, {skipped[info.key]}")
            continue
        s = shapes[chosen]
        raw, lods = ac_cars.car_blob(s, uvs=True) if textures else ac_cars.car_blob(s)
        blob = gzip.compress(raw, compresslevel=6)
        match = info.match if chosen == info.stand_ins[0] else "near"
        entries.append(_entry(info, s, lods, len(blob), len(raw), chosen, match))
        blobs.append(blob)
        images.append(s.images if textures else [])
        log(f"  {info.key}: shape of {chosen} ({match})")
    size = _write(entries, blobs, out, images if textures else None) if entries else 0
    if entries:
        log(f"wrote {out} ({size} bytes): {len(entries)} cars, {len(skipped)} skipped")
    return {"cars": len(entries), "skipped": skipped, "bytes": size}


def _entry(info: CarInfo, s, lods, data_bytes: int, raw_bytes: int, stand_in: str, match: str) -> dict:
    return {
        "key": info.key, "ordinals": [info.number], "make": info.make, "model": info.model, "year": info.year,
        "class": info.cls, "height": round(s.height, 3), "length": round(s.length, 3), "wheels": s.wheels,
        "lights": s.lights, "materials": s.materials, "lods": lods, "shape": {"from": stand_in, "game": "assetto-corsa", "match": match},
        "dataAt": 0, "dataBytes": data_bytes, "rawBytes": raw_bytes,
    }


def _write(entries: list[dict], blobs: list[bytes], path: Path, images: list[list[dict]] | None = None) -> int:
    if hasattr(ac_cars, "write_file"):
        head = {"format": "heat3d-cars", "game": GAME, "source": f"heat3d-acc {__version__}"}
        return ac_cars.write_file(path, head, entries, blobs, images)

    def header() -> bytes:
        return json.dumps({"format": "heat3d-cars", "version": ac_cars.FORMAT_VERSION, "game": GAME,
                           "source": f"heat3d-acc {__version__}", "cars": entries}, separators=(",", ":")).encode()

    for _ in range(4):
        start = 12 + len(header())
        start += -start & 3
        at = start
        for e, b in zip(entries, blobs):
            e["dataAt"] = at
            at += len(b)
        h = header()
        if 12 + len(h) + (-(12 + len(h)) & 3) == start:
            break
    else:
        raise RuntimeError("the car file's header did not settle")
    out = bytearray(ac_cars.MAGIC + struct.pack("<I", len(h)) + h)
    out += b" " * (-len(out) & 3)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(out)
        for b in blobs:
            f.write(b)
    return path.stat().st_size
