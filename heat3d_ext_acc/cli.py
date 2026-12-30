"""
heat3d-acc-maps: Assetto Corsa Competizione tracks, cars and catalogue from your own install, for 3DHeat.

    heat3d-acc-maps games [--json]                 where ACC (and Assetto Corsa, for the cars' shapes) are
    heat3d-acc-maps tracks [--json]                every track with a racing line in the install
    heat3d-acc-maps course <lap|session|track>     a track as a course (.glb + .course.json); with the
                                                   archive's key (--key) the track's own scenery too
    heat3d-acc-maps cars -o file.h3dcars           every car's shape, for the Race tab (needs Assetto Corsa)
    heat3d-acc-maps catalogue [--json] [-o file]   the cars (class, year) and the tracks (length, country)
    heat3d-acc-maps paks [--json]                  what the game's Unreal archives allow

Exit status: 0 done; 1 reading or writing failed; 2 nothing found (no install,
no such track; the message says which).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__

TOOL = "heat3d-acc-maps"
SUBDIR = "assetto-corsa-competizione"


def _install(given: str | None) -> Path | None:
    from .install import find

    p = find(given)
    if p is None:
        where = f"in {given}" if given else "in any Steam library"
        print(f"Assetto Corsa Competizione is not installed {where}; name its folder with --install", file=sys.stderr)
    return p


def _levels() -> Path:
    env = os.environ.get("HEAT3D_LEVELS")
    return Path(env) / SUBDIR if env else Path(".")


def cmd_games(a) -> int:
    from .install import find, find_ac, replay_folders

    acc, ac = find(a.install), find_ac(a.ac_install)
    doc = {"acc": str(acc) if acc else None, "assettoCorsa": str(ac) if ac else None,
           "replayFolders": [str(p) for p in replay_folders()]}
    if a.json:
        print(json.dumps(doc, indent=1))
        return 0
    print(f"Assetto Corsa Competizione  {doc['acc'] or 'not installed'}")
    print(f"Assetto Corsa (car shapes)  {doc['assettoCorsa'] or 'not installed'}")
    for p in doc["replayFolders"]:
        print(f"replays: {p}")
    return 0


def _track_rows(install: Path) -> list[dict]:
    from .course import all_tracks
    from .data import TRACK_BY_KEY

    rows = []
    for t in all_tracks(install):
        meta = TRACK_BY_KEY.get(t.key)
        rows.append({"id": t.key, "name": t.title, "length": meta.length if meta else None,
                     "country": meta.country if meta else None, "year": meta.year if meta else None})
    return rows


def cmd_tracks(a) -> int:
    install = _install(a.install)
    if install is None:
        return 2
    rows = _track_rows(install)
    if a.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    else:
        for r in rows:
            length = f"{r['length'] / 1000:.2f} km" if r["length"] else ""
            print(f"{r['id']:20s} {length:>9s}  {r['name']}")
        print(f"{len(rows)} tracks")
    return 0 if rows else 2


def _track_of(arg: str) -> str:
    """A track name, or the track a lap or session file names."""
    p = Path(arg)
    if p.suffix.lower() == ".json" and p.is_file():
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return ""
        if not doc.get("track") and doc.get("laps"):
            doc = doc["laps"][0]
        return str(doc.get("track") or "")
    return arg


def cmd_course(a) -> int:
    from .course import find_track, write

    install = _install(a.install)
    if install is None:
        return 2
    name = _track_of(a.what)
    track = find_track(install, name)
    if track is None:
        print(f"no ACC track called {name!r}; `{TOOL} tracks` lists them", file=sys.stderr)
        return 2
    out = Path(a.out) if a.out else _levels() / "courses"
    try:
        from .scenery import find_key

        key = None if a.no_scenery else find_key(a.key)
        write(track, out, install=install, key=key, scenery_on=not a.no_scenery)
    except (OSError, ValueError) as e:
        print(f"{track.key}: {e}", file=sys.stderr)
        return 1
    return 0


def cmd_cars(a) -> int:
    from .cars import build
    from .install import find_ac

    ac = find_ac(a.ac_install)
    if ac is None:
        print("the cars' shapes come from Assetto Corsa (the first game), which is not installed; "
              "name its folder with --ac-install", file=sys.stderr)
        return 2
    out = Path(a.out) if a.out else _levels() / f"{SUBDIR}.h3dcars"
    try:
        r = build(ac, out, only=a.only, textures=not a.no_textures)
    except OSError as e:
        print(f"writing {out}: {e}", file=sys.stderr)
        return 1
    return 0 if r["cars"] else 2


def catalogue() -> dict:
    from .data import CARS, TRACKS

    return {
        "format": "heat3d-acc-catalogue",
        "version": 1,
        "game": "assetto-corsa-competizione",
        "extractor": __version__,
        "cars": [{"id": c.key, "number": c.number, "name": c.name, "brand": c.make, "model": c.model, "year": c.year,
                  "class": c.cls, "shapeFrom": c.stand_ins[0], "shapeMatch": c.match} for c in CARS],
        "tracks": [{"id": t.key, "name": t.name, "length": t.length, "country": t.country, "year": t.year} for t in TRACKS],
    }


def cmd_catalogue(a) -> int:
    install = _install(a.install)
    if install is None:
        return 2
    doc = catalogue()
    have = {r["id"] for r in _track_rows(install)}
    for t in doc["tracks"]:
        t["installed"] = t["id"] in have
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"wrote {a.out}: {len(doc['cars'])} cars, {len(doc['tracks'])} tracks")
    elif a.json:
        print(text)
    else:
        for c in doc["cars"]:
            print(f"{c['id']:32s} {c['class']:4s} {c['year']}  {c['name']}")
        print(f"{len(doc['cars'])} cars, {len(doc['tracks'])} tracks")
    return 0


def cmd_paks(a) -> int:
    from heat3d_ext_ac.others import pak_info

    from .install import paks_folder

    install = _install(a.install)
    if install is None:
        return 2
    info = [pak_info(p) for p in sorted(paks_folder(install).glob("*.pak"))]
    enc = [i for i in info if i.get("encryptedIndex")]
    doc = {"install": str(install), "paks": info,
           "summary": f"{len(info)} archives, {len(enc)} with an encrypted index"
                      + ("; with the archive's key (course --key) the tracks' scenery comes from them, "
                         "else the tracks and cars come from the plain files" if enc else "")}
    if a.json:
        print(json.dumps(doc, indent=1))
    else:
        for i in info:
            print(f"{i['file']:32s} v{i.get('version', '?')}  {'encrypted index' if i.get('encryptedIndex') else 'plain index'}")
        print(doc["summary"])
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=TOOL, description=__doc__.split("\n\n")[0].split(": ", 1)[-1])
    p.add_argument("--version", action="version", version=f"{TOOL} {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def install_arg(q):
        q.add_argument("--install", default=None, help="the ACC folder, when it is in no Steam library")

    q = sub.add_parser("games", help="where ACC (and Assetto Corsa, for the cars) are installed")
    q.add_argument("--json", action="store_true")
    q.add_argument("--ac-install", default=None, help="the Assetto Corsa folder")
    install_arg(q)
    q.set_defaults(run=cmd_games)

    q = sub.add_parser("tracks", help="every track with a racing line in the install")
    q.add_argument("--json", action="store_true")
    install_arg(q)
    q.set_defaults(run=cmd_tracks)

    q = sub.add_parser("course", help="a track as a course: <track>.glb and <track>.course.json")
    q.add_argument("what", help="a track (spa, Paul_Ricard ...) or a lap or session file that names one")
    q.add_argument("-o", "--out", default=None, help="the folder (default: $HEAT3D_LEVELS/assetto-corsa-competizione/courses)")
    q.add_argument("--key", default=None,
                   help="the game archive's AES key (64 hex digits, or a file holding it), if you hold one; "
                        "else $HEAT3D_ACC_KEY or the key file %%LOCALAPPDATA%%/3DHeat/keys/assetto-corsa-competizione.key")
    q.add_argument("--no-scenery", action="store_true", help="the road and the racing line only")
    install_arg(q)
    q.set_defaults(run=cmd_course)

    q = sub.add_parser("cars", help="every car's shape in one car file (needs Assetto Corsa installed)")
    q.add_argument("-o", "--out", default=None, help="the .h3dcars file")
    q.add_argument("--only", nargs="*", default=None, help="just these cars (ACC carModel names)")
    q.add_argument("--ac-install", default=None, help="the Assetto Corsa folder")
    q.add_argument("--no-textures", action="store_true",
                   help="flat colours only (version 2); textures need heat3d-ext-ac 0.6.0 or later")
    install_arg(q)
    q.set_defaults(run=cmd_cars)

    q = sub.add_parser("catalogue", help="the cars and the tracks")
    q.add_argument("--json", action="store_true")
    q.add_argument("-o", "--out", default=None, help="write the catalogue to this JSON file")
    install_arg(q)
    q.set_defaults(run=cmd_catalogue)

    q = sub.add_parser("paks", help="what the game's Unreal archives allow")
    q.add_argument("--json", action="store_true")
    install_arg(q)
    q.set_defaults(run=cmd_paks)
    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("-h", "--help", "--version") and not argv[0].startswith("-"):
        try:
            from .update import startup

            startup("heat3d_ext_acc")
        except Exception:
            pass
    a = parser().parse_args(argv)
    try:
        return a.run(a)
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
