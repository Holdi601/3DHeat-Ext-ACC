"""
A track's own scenery out of the game's Unreal archive: every model the map
places, in the pictures it is drawn in, and the trees, bushes, tyre walls and
crowds the map scatters as instanced kinds with every level of detail the
models have.

The archive's index is encrypted. With the archive's key - one you hold, given
as `--key`, `HEAT3D_ACC_KEY` (64 hex digits) or the key file (see `key_file`)
- the map (`/Game/Maps/<track>`) is read with 3DHeat GameFiles' Unreal 4
readers: placements up the attach chain, static meshes with their sections
and UVs, materials up their parents, Texture2D pixels. This tool holds no key
and recovers none; without one the course is the racing line's road only.

What is drawn and how:
- Each placed model at its finest level, its sections grouped by the picture
  they are drawn in: the material's base colour texture (a parameter named
  albedo / base colour / diffuse, else the one colour picture the material
  uses), cut out where the material is masked, see-through where it is
  translucent; a material without a picture in its colour.
- Instanced foliage as kinds (`glbscene.py`): the model's levels as the game
  keeps them, switched at the game's own screen sizes - level i is drawn while
  the model's bounding sphere covers at least screen size i of the screen's
  height - turned into distances at the viewer's reference view (60 degrees
  vertically): d = r cot(30 deg) / s, r the sphere's radius at the kinds'
  median size.
- Left out: grass blades and track marbles (the game scatters millions near
  the camera only), the game's helper shapes (player starts, cameras' boxes,
  basic shapes, editor references, the track map outline every track floats
  150-450 m above itself for the television graphics), collision models and
  the far-view proxies (HLOD), which repeat what is already there.

Unreal's frame (centimetres, X forward, Y right, Z up) becomes the game's
world frame of the racing line and the shared memory: (x, z, y) / 100 - the
same swap the line's file uses - so laps lie on the scenery as recorded.
"""

from __future__ import annotations

import io
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import glbscene
from .install import paks_folder

#: The swap from Unreal's axes to the game's world (Y up), as a row-vector matrix.
SWAP = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
#: Pictures no larger than this (pixels on a side).
LARGEST = 1024
KIND_LARGEST = 512
#: A placed model's world extent past this (metres) is a sky or a backdrop: left out.
MAX_EXTENT = 30000.0
#: cot(30 deg): the viewer's reference view is 60 degrees high.
COT30 = 1.7320508

SKIP_MESH = re.compile(
    r"^/Engine/|/TrackActors/|/characters/pit_crew/reference|/UltraDynamicSky/|/Maps/HLOD/|/physics/|"
    r"Driver_podium|/marbles/|fireworks|track_?map", re.I)
#: Sections drawn in these materials are left out: rubber and marbles laid over the road.
SKIP_MATERIAL = re.compile(r"/marbles|marbles\.|skidmark|rubber_?decal", re.I)
GRASS = re.compile(r"grass|clover|herb|/marbles/|weed|flower", re.I)
PLANT = re.compile(r"tree|bush|shrub|pine|cedar|birch|oak|spruce|fir|palm|hedge|plant|forest|cypress|poplar|willow|"
                   r"rock|limestone|sandstone|stone", re.I)

CATEGORIES = [
    (re.compile(r"kerb|curb|rumble", re.I), "ground:kerbs"),
    (re.compile(r"grail|guard_?rail|barrier|armco|fence|wall|tyre|tire|jersey|catch|debris", re.I), "structure:barriers"),
    (re.compile(r"sand|gravel|dirt", re.I), "ground:sand"),
    (re.compile(r"grass|terrain|ground|landscape|lawn|soil|field|meadow", re.I), "ground:terrain"),
    (re.compile(r"asph|aspalt|asphalt|tarmac|road|track_|pitlane|pit_lane|concrete|paint|line", re.I), "ground:road"),
    (re.compile(r"tree|bush|shrub|pine|cedar|birch|forest|leaf|leaves|foliage|hedge", re.I), "structure:trees"),
]
COLOUR = {
    "ground:road": (0.30, 0.31, 0.33, 1.0),
    "ground:kerbs": (0.78, 0.25, 0.22, 1.0),
    "ground:terrain": (0.30, 0.45, 0.24, 1.0),
    "ground:sand": (0.76, 0.67, 0.47, 1.0),
    "structure:barriers": (0.72, 0.72, 0.70, 1.0),
    "structure:trees": (0.16, 0.30, 0.12, 1.0),
    "structure:objects": (0.62, 0.62, 0.60, 1.0),
}

#: Texture parameter names that hold the base colour, best first.
COLOUR_PARAM = re.compile(r"albedo|base ?colou?r|basecolou?r|diffuse|^base$|^colou?r$|^albedo|_albedo|basetex|maintex|"
                          r"^tex(ture)?$|^d$|colou?r ?tex|albedo_texture", re.I)
NOT_COLOUR = re.compile(r"(^|[_ \-])n(m|rm)?($|[_ \-])|normal|_nm|nm_|mask|wet|rough|metallic|metalness|_metal$|spec|_ao|^ao|"
                        r"ao$|disp|height|emiss|rubber|scuff|noise|detail_|_detail|packed|mrs|(^|_)orm($|_)|"
                        r"(^|[_ ])map($|[_ ])|map_texture|opacity|alpha|bump|grunge|dirt_map|"
                        r"lightmap|flow|cube|reflect|gradient|lut|ramp|puddle|rain|drops|decal|(^|_)nor($|_)|_nml?$|marks", re.I)
GENERIC = re.compile(r"^(Default|BaseFlatten|BlendFunc|Debug|flipbook|TilingNoise|Good64x64|HeatmapGradient|EXT_|"
                     r"Aluminum|noise|T_Default|T_EV_Blank|WhiteSquare|Black|White|T_Black|T_White|DefaultDiffuse)", re.I)


def key_file() -> Path:
    """Where the archive's key may be kept on this machine (one line, 64 hex digits, `0x` allowed)."""
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return Path(base) / "3DHeat" / "keys" / "assetto-corsa-competizione.key"


def find_key(given: str | None = None) -> bytes | None:
    """The archive key: `given` (hex or a file), else `HEAT3D_ACC_KEY`, else the key file; None without one."""
    for text in (given, os.environ.get("HEAT3D_ACC_KEY")):
        if text:
            p = Path(text)
            if len(text) < 260 and p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")
            return _hex_key(text)
    f = key_file()
    if f.is_file():
        return _hex_key(f.read_text(encoding="utf-8", errors="replace"))
    return None


def _hex_key(text: str) -> bytes:
    t = text.strip().split()[0] if text.strip() else ""
    t = t[2:] if t.lower().startswith("0x") else t
    key = bytes.fromhex(t)
    if len(key) != 32:
        raise ValueError(f"the ACC archive key is 32 bytes (64 hex digits); this one has {len(key)}")
    return key


def archive(install: Path) -> Path:
    return paks_folder(install) / "AC2-WindowsNoEditor.pak"


def open_packages(install: Path, key: bytes):
    from heat3d_gamefiles.pak import PakArchive
    from heat3d_gamefiles.unreal4 import Packages4

    return Packages4([PakArchive(archive(install), aes_key=key)])


def map_name(packages, track: str) -> str | None:
    """The map package of a track (`spa` -> `/Game/Maps/spa`, `hungaroring` -> `/Game/Maps/Hungaroring`)."""
    want = f"/game/maps/{track.lower()}"
    return want if packages.find(want) is not None else None


def to_world(points_cm: np.ndarray) -> np.ndarray:
    return (np.asarray(points_cm, np.float64)[:, :3] @ SWAP) / 100.0


def category(*names: str) -> str:
    text = " ".join(n.rsplit("/", 1)[-1] for n in names if n)
    for pat, cat in CATEGORIES:
        if pat.search(text):
            return cat
    return "structure:objects"


@dataclass
class Look:
    """How a material is drawn: a picture (its index) or a colour, and its alpha mode."""

    image: int | None
    colour: tuple
    alpha: str = "OPAQUE"
    cutoff: float = 0.33
    source: str = ""


@dataclass
class Report:
    track: str
    placements: int = 0
    drawn: int = 0
    skipped: Counter = field(default_factory=Counter)
    triangles: int = 0
    textured_triangles: int = 0
    kinds: int = 0
    kind_instances: int = 0
    kind_levels: int = 0
    images: int = 0
    missing_meshes: int = 0

    def as_dict(self) -> dict:
        return {"placements": self.placements, "drawn": self.drawn, "skipped": dict(self.skipped),
                "triangles": self.triangles, "texturedTriangles": self.textured_triangles, "kinds": self.kinds,
                "kindInstances": self.kind_instances, "kindLevels": self.kind_levels, "images": self.images,
                "missingMeshes": self.missing_meshes}


class Looks:
    """Materials -> looks, pictures decoded and encoded once each."""

    def __init__(self, packages) -> None:
        self.packages = packages
        self.images: list[tuple[bytes, str]] = []
        self._image_of: dict[tuple[str, int], tuple[int | None, bool, tuple]] = {}
        self._look_of: dict[tuple[str, int], Look] = {}

    def _package(self, path: str):
        try:
            return self.packages.open(path.split(".", 1)[0])
        except Exception:  # noqa: BLE001 - a package that does not read is a material without a picture
            return None

    def _chain(self, path: str):
        """(package, properties) of the material and each of its parents, nearest first."""
        from heat3d_gamefiles.unreal4 import ObjectRef

        out, seen = [], set()
        while path and path not in seen and len(out) < 8:
            seen.add(path)
            pkg = self._package(path)
            if pkg is None:
                break
            exp = next((e for e in pkg.exports if "Material" in pkg.class_name(e)), None)
            if exp is None:
                break
            try:
                props, _ = pkg.properties(exp)
            except Exception:  # noqa: BLE001
                props = {}
            out.append((pkg, props))
            parent = props.get("Parent")
            path = pkg.object_path(parent.index) if isinstance(parent, ObjectRef) and parent else ""
        return out

    def picture(self, path: str, largest: int) -> tuple[int | None, bool, tuple]:
        """(image index, has a real alpha, mean colour) of a texture, read once per size."""
        key = (path.lower(), largest)
        if key in self._image_of:
            return self._image_of[key]
        from PIL import Image
        from heat3d_gamefiles.unreal4texture import read_texture4

        found: tuple[int | None, bool, tuple] = (None, False, (0.6, 0.6, 0.6, 1.0))
        pkg = self._package(path)
        if pkg is not None:
            try:
                px = read_texture4(pkg, largest=largest)
                alpha = bool((px[:, :, 3] < 250).mean() > 0.01)
                mean = tuple(float(v) / 255 for v in px[:, :, :3].reshape(-1, 3).mean(axis=0)) + (1.0,)
                buf = io.BytesIO()
                if alpha:
                    Image.fromarray(px, "RGBA").save(buf, "PNG", optimize=False, compress_level=6)
                    mime = "image/png"
                else:
                    Image.fromarray(px[:, :, :3], "RGB").save(buf, "JPEG", quality=88)
                    mime = "image/jpeg"
                self.images.append((buf.getvalue(), mime))
                found = (len(self.images) - 1, alpha, mean)
            except Exception:  # noqa: BLE001 - an unreadable picture leaves the material in its colour
                pass
        self._image_of[key] = found
        return found

    def look(self, material: str, fallback_colour: tuple, largest: int = LARGEST) -> Look:
        key = (material.lower(), largest)
        if key in self._look_of:
            return self._look_of[key]
        from heat3d_gamefiles.unreal4 import ObjectRef

        chain = self._chain(material) if material else []
        params: dict[str, str] = {}
        imports: list[str] = []
        blend, cutoff = "", 0.33
        colour = None
        for pkg, props in chain:
            for t in props.get("TextureParameterValues") or []:
                name = str((t.get("ParameterInfo") or {}).get("Name", ""))
                v = t.get("ParameterValue")
                if name and name not in params and isinstance(v, ObjectRef) and v:
                    params[name] = pkg.object_path(v.index)
            for v in props.get("VectorParameterValues") or []:
                name = str((v.get("ParameterInfo") or {}).get("Name", ""))
                val = v.get("ParameterValue")
                if colour is None and re.search(r"colou?r|albedo|tint", name, re.I) and not re.search(
                        r"rubber|marble|emiss|deposit|fog|wet|sss", name, re.I) and isinstance(val, tuple) and len(val) >= 3:
                    colour = tuple(float(min(1.0, max(0.0, c))) ** (1 / 2.2) for c in val[:3]) + (1.0,)
            over = props.get("BasePropertyOverrides") or {}
            if isinstance(over, dict):
                if not blend and over.get("bOverride_BlendMode") and over.get("BlendMode"):
                    blend = str(over.get("BlendMode"))
                if over.get("OpacityMaskClipValue") is not None:
                    cutoff = float(over["OpacityMaskClipValue"])
            if not blend and props.get("BlendMode"):
                blend = str(props.get("BlendMode"))
            for imp in pkg.imports:
                if imp.class_name == "Texture2D":
                    imports.append(imp.name)
        import_paths: dict[str, str] = {}
        for pkg, _props in chain:
            for i, imp in enumerate(pkg.imports):
                if imp.class_name == "Texture2D":
                    import_paths.setdefault(imp.name, pkg.object_path(-(i + 1)))
        picked = pick_colour_texture(params, [import_paths.get(n, "") for n in imports])
        alpha = "OPAQUE"
        if "Masked" in blend:
            alpha = "MASK"
        elif "Translucent" in blend or "Additive" in blend:
            alpha = "BLEND"
        image, has_alpha, mean = (None, False, colour or fallback_colour)
        if picked:
            image, has_alpha, mean = self.picture(picked, largest)
        if alpha == "MASK" and not has_alpha:
            alpha = "OPAQUE"
        base = colour or (mean if image is None and picked else fallback_colour)
        if alpha == "BLEND":
            base = tuple(base[:3]) + (0.35,)
        look = Look(image, base, alpha, cutoff, picked)
        self._look_of[key] = look
        return look


def pick_colour_texture(params: dict[str, str], imports: list[str]) -> str:
    """
    The base colour picture of a material: a texture parameter named for it
    (albedo, base colour, diffuse ...), else a parameter that is no other kind
    of map, else the one colour picture among the textures the material and
    its parents use; '' when there is none.
    """
    good = [p for n, p in params.items() if p and COLOUR_PARAM.search(n) and not NOT_COLOUR.search(n)]
    if good:
        return good[0]
    leaf = lambda p: p.rsplit("/", 1)[-1].split(".", 1)[0]  # noqa: E731
    loose = [p for n, p in params.items() if p and not NOT_COLOUR.search(n) and not NOT_COLOUR.search(leaf(p))
             and not GENERIC.match(leaf(p))]
    if loose:
        return loose[0]
    cands = [p for p in imports if p and not GENERIC.match(leaf(p)) and not NOT_COLOUR.search(leaf(p))]
    return cands[0] if cands else ""


def placement_rows(instances: np.ndarray) -> np.ndarray:
    """
    Unreal instance matrices (n, 4, 4; row vectors, cm) as 3 x 4 placements of
    a shape in metres in the game's frame (column vectors): world = v_ue M + t
    and v_shape = v_ue S / 100 give world_game = v_shape (S M S) + t S / 100.
    """
    inst = np.asarray(instances, np.float64)
    a_row = SWAP @ inst[:, :3, :3] @ SWAP
    t = (inst[:, 3, :3] @ SWAP) / 100.0
    return np.concatenate([np.transpose(a_row, (0, 2, 1)), t[:, :, None]], axis=2)


def lod_distances(radius: float, screens: list[float], levels: int) -> list[float] | None:
    """
    The distance up to which each level but the last is drawn: level i + 1
    takes over where the bounding sphere (radius in metres, at the placements'
    size) covers less than its screen size s of the screen's height, at the
    viewer's 60-degree reference view: d = r cot(30 deg) / s. A level without a
    size gets half of the one before; the distances never fall.
    """
    if levels < 2 or len(screens) < levels or radius <= 0:
        return None
    out: list[float] = []
    for i in range(1, levels):
        s = screens[i] if screens[i] > 0 else (screens[i - 1] / 2 if screens[i - 1] > 0 else 0.01)
        d = radius * COT30 / s
        out.append(max(d, out[-1] * 1.01) if out else d)
    return out


def _mesh_materials(mesh, placement) -> list[str]:
    own = list(getattr(mesh, "materials", []) or [])
    over = placement.materials if placement is not None else []
    return [over[i] if i < len(over) and over[i] else (own[i] if i < len(own) else "") for i in range(max(len(own), len(over)))]


def build(packages, track: str, *, log=print, kinds: bool = True) -> tuple[list, list, list, Report]:
    """(parts, images, kinds, report) of a track's scenery, in the game's world frame (metres, Y up)."""
    from heat3d_ext_ac import glb as acglb
    from heat3d_gamefiles.unreal4level import read_world
    from heat3d_gamefiles.unreal4mesh import MeshShelf4

    name = map_name(packages, track)
    report = Report(track)
    if name is None:
        report.skipped["no map"] += 1
        return [], [], [], report
    level = read_world(packages, name)
    shelf = MeshShelf4(packages)
    looks = Looks(packages)
    report.placements = len(level.placements)
    runs: dict[tuple, list] = {}  # (category, image, alpha, colour) -> [(positions, faces, uvs)]
    singles = [p for p in level.placements if p.instances is None]
    scattered: dict[str, list] = {}
    for pl in level.placements:
        if pl.instances is not None and len(pl.instances):
            scattered.setdefault(pl.mesh, []).append(pl)
    for pl in singles:
        if not pl.visible:
            report.skipped["hidden"] += 1
            continue
        if not pl.mesh.startswith("/Game/") or SKIP_MESH.search(pl.mesh):
            report.skipped["helper"] += 1
            continue
        mesh = shelf.get(pl.mesh)
        if mesh is None or not mesh.lods:
            report.missing_meshes += 1
            continue
        lod = mesh.lods[0]
        world = to_world(np.c_[lod.positions, np.ones(len(lod.positions))] @ pl.matrix)
        span = world.max(axis=0) - world.min(axis=0)
        if float(span.max()) > MAX_EXTENT:
            report.skipped["backdrop"] += 1
            continue
        mats = _mesh_materials(mesh, pl)
        report.drawn += 1
        mirrored = np.linalg.det(pl.matrix[:3, :3]) < 0
        for sec in lod.sections:
            faces = lod.section_faces(sec)
            if not len(faces):
                continue
            mat = mats[sec.material] if sec.material < len(mats) else ""
            if "WorldGridMaterial" in mat or "/physics/" in mat or "mat_physics" in mat or SKIP_MATERIAL.search(mat):
                continue
            cat = category(pl.mesh, mat)
            look = looks.look(mat, COLOUR[cat])
            # The swap turns the frame's handedness; a mirrored placement turns it back.
            f = faces if mirrored else faces[:, [0, 2, 1]]
            key = (cat, look.image if lod.uvs is not None else None, look.alpha, look.colour if look.image is None or lod.uvs is None else None)
            runs.setdefault(key, []).append((world, f, lod.uvs))
            report.triangles += len(f)
            if key[1] is not None:
                report.textured_triangles += len(f)
    parts = []
    for (cat, image, alpha, colour), pieces in runs.items():
        used_pos, used_tri, used_uv, offset = [], [], [], 0
        for world, faces, uvs in pieces:
            idx = np.unique(faces)
            remap = np.full(len(world), -1, np.int64)
            remap[idx] = np.arange(len(idx))
            used_pos.append(world[idx])
            used_tri.append(remap[faces] + offset)
            if image is not None:
                used_uv.append(uvs[idx])
            offset += len(idx)
        pos = np.concatenate(used_pos).astype(np.float32)
        tri = np.concatenate(used_tri).astype(np.uint32)
        look_colour = colour or (1.0, 1.0, 1.0, 1.0)
        parts.append(acglb.Part(cat, pos, tri, look_colour, uvs=np.concatenate(used_uv) if image is not None else None,
                                image=image, alpha=alpha, cutoff=0.33, material=f"{cat} {image}" if image is not None else cat))
    kind_list = []
    if kinds:
        kind_list = _kinds(scattered, shelf, looks, track, report)
    report.images = len(looks.images)
    log(f"{track}: {report.drawn} models ({report.triangles} triangles, {report.textured_triangles} in pictures), "
        f"{report.kinds} kinds ({report.kind_instances} placed), {report.images} pictures")
    return parts, looks.images, kind_list, report


def _kinds(scattered: dict, shelf, looks: Looks, track: str, report: Report) -> list:
    out = []
    for mesh_path, pls in sorted(scattered.items()):
        if not mesh_path.startswith("/Game/") or SKIP_MESH.search(mesh_path) or GRASS.search(mesh_path):
            report.skipped["grass or helper kind"] += sum(len(p.instances) for p in pls)
            continue
        pls = [p for p in pls if p.visible]
        if not pls:
            continue
        mesh = shelf.get(mesh_path)
        if mesh is None or not mesh.lods:
            report.missing_meshes += 1
            continue
        inst = np.concatenate([p.instances for p in pls])  # (n, 4, 4) row vectors, cm
        mats = _mesh_materials(mesh, pls[0])
        model = mesh_path.rsplit("/", 1)[-1].split(".", 1)[0]
        plant = bool(PLANT.search(mesh_path))
        cat = "structure:trees" if plant else category(mesh_path)
        shapes = []
        for lod in mesh.lods:
            pos = (lod.positions.astype(np.float64) @ SWAP) / 100.0
            runs = []
            for sec in lod.sections:
                faces = lod.section_faces(sec)[:, [0, 2, 1]]
                mat = mats[sec.material] if sec.material < len(mats) else ""
                look = looks.look(mat, COLOUR[cat], KIND_LARGEST)
                image = look.image if lod.uvs is not None else None
                runs.append((faces, image, look.alpha if image is not None else ("BLEND" if look.alpha == "BLEND" else "OPAQUE"),
                             look.colour if image is None else (1.0, 1.0, 1.0, look.colour[3])))
            shapes.append(glbscene.Shape(pos.astype(np.float32), runs, lod.uvs))
        rows = placement_rows(inst)
        radius = float(mesh.bounds[2]) / 100.0 if mesh.bounds else float(np.linalg.norm(shapes[0].positions, axis=1).max())
        size = float(np.median(np.linalg.norm(rows[:, :, :3], axis=1).max(axis=1)))
        distances = lod_distances(radius * size, list(getattr(mesh, "screen_sizes", []) or []), len(shapes))
        kind = glbscene.Kind(
            name=f"{'plants' if plant else 'props'}:{track} {model}", shapes=shapes, rows=rows.astype(np.float32),
            lod_distances=distances, labels=[f"lod{i}" for i in range(len(shapes))],
            draw_as=None if plant else "structure",
            extras={"lodDistanceSource": "game"} if distances else {})
        out.append(kind)
        report.kinds += 1
        report.kind_instances += kind.count
        report.kind_levels += len(shapes)
    return out
