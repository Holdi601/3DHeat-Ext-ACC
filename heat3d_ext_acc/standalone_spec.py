"""
The standalone app's description of this tool (app/spec.py): the ACC install
it reads, its tracks as the maps the app keeps current (a track whose racing
line changes in a game update is `changed`, a new track `new`), and the car
file and the catalogue as content entries. `python -m
heat3d_ext_acc.standalone_spec` runs the app from a checkout; the release
executables run the same.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import __version__
from .app.spec import Check, GameSpec, Input, MapSource, Spec, Task, game_folders

TOOL = "heat3d-acc-maps"
SUBDIR = "assetto-corsa-competizione"
#: Courses made by an older version than this are `outdated` (bump when the output changes).
OUTPUT_VERSION = "0.3.1"
#: Content entry -> (title, the file it writes under the game's levels folder, the tool's verb).
CONTENT = {
    "catalog": ("Catalogue (cars and tracks)", "catalogue.json", "catalogue"),
    "cars": ("Cars (one file for the viewer)", f"{SUBDIR}.h3dcars", "cars"),
}


def _find(given: str | None) -> Path | None:
    from .install import find

    return find(given)


def _build(install: Path) -> str | None:
    return None


def _maps(install: Path) -> list[MapSource]:
    from .course import all_tracks
    from .data import TRACK_BY_KEY

    out = []
    for t in all_tracks(install):
        meta = TRACK_BY_KEY.get(t.key)
        out.append(MapSource(t.key, t.title, t.sources(), note=f"{meta.country} {meta.year}" if meta else ""))
    return out


def _extract(install: Path, source: MapSource, out: Path, log) -> list[Path]:
    from .course import find_track, write
    from .scenery import find_key

    track = find_track(install, source.id)
    if track is None:
        raise FileNotFoundError(f"{source.id} is no longer in {install}")
    key = find_key()
    if key is None and _has_scenery(out / "courses" / f"{track.key}.course.json"):
        raise RuntimeError("kept as it is: this course holds the track's scenery, and without the archive's key "
                           "only the bare road could be written over it")
    return write(track, out / "courses", log=log, install=install, key=key)


def _has_scenery(card: Path) -> bool:
    """Whether the course beside this card was written with the track's scenery."""
    try:
        doc = json.loads(card.read_text(encoding="utf-8"))
        return bool((doc.get("scenery") or {}).get("placements")) and card.with_name(card.name.replace(".course.json", ".glb")).is_file()
    except (OSError, ValueError, AttributeError):
        return False


def _existing(out: Path, source: MapSource) -> list[Path]:
    return [p for p in (out / "courses" / f"{source.id}.glb", out / "courses" / f"{source.id}.course.json") if p.is_file()]


def _content_source(cid: str, sources: list[Path]) -> MapSource:
    m = MapSource(cid, CONTENT[cid][0], sources)
    m.kind = cid
    return m


def _contents(install: Path) -> list[MapSource]:
    from .course import all_tracks
    from .install import find_ac

    lines = [t.line_file for t in all_tracks(install)]
    out = [_content_source("catalog", lines)]
    ac = find_ac()
    if ac is not None:
        # Files, not the folder: the app fingerprints each source by its bytes.
        out.append(_content_source("cars", sorted((ac / "content" / "cars").glob("*/ui/ui_car.json"))))
    return out


def _extract_content(install: Path, m: MapSource, out: Path, log) -> list[Path]:
    from . import cli

    _title, name, verb = CONTENT[m.id.split(":", 1)[-1]]
    target = out / name
    target.parent.mkdir(parents=True, exist_ok=True)
    code = cli.main([verb, "--install", str(install), "-o", str(target)])
    if code != 0 or not target.is_file():
        raise RuntimeError(f"{TOOL} {verb} exited {code}")
    return [target]


def _install_args() -> list[str]:
    p = game_folders(SPEC).get("acc")
    return ["--install", str(p)] if p else []


def _checks(found: dict, levels: Path) -> list[Check]:
    from .install import cache_folder, find_ac

    install = found.get("acc")
    if install is None:
        return []
    cache = cache_folder(install)
    ac = find_ac()
    return [
        Check("lines", "Racing lines (AC2/Content/Cache)", cache.is_dir(), str(cache)),
        Check("ac", "Assetto Corsa installed (for the cars' shapes)", ac is not None,
              str(ac) if ac else "install Assetto Corsa for the car file; tracks and catalogue work without it"),
    ]


SPEC = Spec(
    id="heat3d-acc",
    name="3DHeat ACC",
    repo="Holdi601/3DHeat-Ext-ACC",
    version=__version__,
    tools={TOOL: "heat3d_ext_acc.cli:main"},
    default_tool=TOOL,
    description="Assetto Corsa Competizione tracks as 3DHeat courses, every car's shape and the catalogue",
    module="heat3d_ext_acc.standalone_spec",
    games=[GameSpec(
        key="acc", label="Assetto Corsa Competizione", find=_find, subdir=SUBDIR, build=_build,
        maps=_maps, extract=_extract, existing_outputs=_existing, output_version=OUTPUT_VERSION,
        platforms=("windows-x64", "linux-x64"), contents=_contents, extract_content=_extract_content,
    )],
    checks=_checks,
    tasks=[
        Task(
            "course", "Course of a lap's track",
            [Input("lap", "A recorded lap or session file (its track)", "file")],
            lambda v, levels: [TOOL, "course", v["lap"], "-o", str(levels / SUBDIR / "courses"), *_install_args()],
            help="the track the lap was driven on: the road, the racing line and the start line",
        ),
        Task(
            "cars", "Car file",
            [],
            lambda v, levels: [TOOL, "cars", "-o", str(levels / SUBDIR / f"{SUBDIR}.h3dcars"), *_install_args()],
            help="every car's shape and size, for the Race tab (from Assetto Corsa; stays on this machine)",
        ),
        Task(
            "catalogue", "Catalogue",
            [],
            lambda v, levels: [TOOL, "catalogue", "-o", str(levels / SUBDIR / "catalogue.json"), *_install_args()],
            help="the cars' class and year; the tracks' lengths and countries",
        ),
    ],
    min_free_gb=1.0,
    notice="Not affiliated with or endorsed by the makers or publishers of Assetto Corsa Competizione.",
)

if __name__ == "__main__":
    from .app.entry import main
    from .update import apply

    raise SystemExit(main(SPEC, apply_source=apply))
