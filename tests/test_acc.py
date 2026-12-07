"""The ACC readers and commands on a made-up install."""

from __future__ import annotations

import json
import struct

import numpy as np
import pytest

from heat3d_ext_ac import cars as ac_cars
from heat3d_ext_acc import ailine, cli, course, data
from heat3d_ext_acc.cars import build

from .fixtures import ai_v8, make_ac, make_acc


def test_racing_line_version_8():
    line = ailine.parse(ai_v8(n=100, radius=200.0))
    assert line.version == 8 and line.positions.shape == (100, 3)
    assert line.length == pytest.approx(2 * np.pi * 200, rel=0.01)
    assert line.extra["sideLeft"][0] == pytest.approx(6.0) and line.extra["sideRight2"][0] == pytest.approx(5.0)
    left, right = line.edges()
    # Left is `normal x forward`: on this ring (forward turning from +X to +Z) that is the outside,
    # the side the game's files keep less room on when the line turns that way.
    r_left, r_right = np.linalg.norm(left[:, [0, 2]], axis=1), np.linalg.norm(right[:, [0, 2]], axis=1)
    assert np.allclose(r_left, 206, atol=0.1) and np.allclose(r_right, 196, atol=0.1)


def test_racing_line_version_7():
    n = 10
    raw = struct.pack("<4i", 7, n, 0, 0) + b"".join(struct.pack("<4fi", i, 0, 0, i, i) for i in range(n))
    raw += struct.pack("<i", n) + bytes(72 * n)
    line = ailine.parse(raw)
    assert line.version == 7 and line.positions[3, 0] == 3 and "grade" in line.extra


def test_not_a_line():
    with pytest.raises(ailine.Unreadable):
        ailine.parse(struct.pack("<4i", 8, 1 << 20, 0, 0))


def test_tracks_and_course(tmp_path, capsys):
    install = make_acc(tmp_path)
    assert cli.main(["tracks", "--json", "--install", str(install)]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in rows] == ["monza", "spa"] and rows[1]["length"] == 7004.0
    # The track as a session file names it: capitalised.
    session = tmp_path / "s.json"
    session.write_text(json.dumps({"format": "heat3d-session", "track": "Spa", "laps": []}), encoding="utf-8")
    out = tmp_path / "courses"
    assert cli.main(["course", str(session), "-o", str(out), "--install", str(install)]) == 0
    info = json.loads((out / "spa.course.json").read_text(encoding="utf-8"))
    assert info["game"] == "assetto-corsa-competizione" and info["loop"] is True
    assert set(info["parts"]) == {"ground:road", "line:racing", "marker:start-finish"}
    assert len(info["racingLine"]["x"]) == 200 and info["timing"][0]["index"] == 0
    glb = (out / "spa.glb").read_bytes()
    assert glb[:4] == b"glTF" and b"ground:road" in glb
    assert cli.main(["course", "nowhere", "--install", str(install)]) == 2


def test_road_faces_up(tmp_path):
    install = make_acc(tmp_path)
    parts, _info = course.build(course.find_track(install, "monza"))
    road = next(p for p in parts if p.name == "ground:road")
    p, t = road.positions, road.triangles
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    assert (n[:, 1] > 0).all()


def test_cars_from_assetto_corsa(tmp_path, capsys):
    ac = make_ac(tmp_path)
    out = tmp_path / "acc.h3dcars"
    r = build(ac, out, only=["mercedes_amg_gt3", "porsche_991_gt3_r", "ferrari_488_gt3", "lexus_rc_f_gt3"], log=lambda s: None)
    assert r["cars"] == 3 and set(r["skipped"]) == {"ferrari_488_gt3"}
    header, blobs = ac_cars.read_pack(out)
    assert header["game"] == "assetto-corsa-competizione"
    by = {c["key"]: c for c in header["cars"]}
    assert by["mercedes_amg_gt3"]["shape"] == {"from": "ks_mercedes_amg_gt3", "game": "assetto-corsa", "match": "same"}
    assert by["lexus_rc_f_gt3"]["shape"]["match"] == "near" and by["lexus_rc_f_gt3"]["ordinals"] == [15]
    assert by["porsche_991_gt3_r"]["length"] > 4 and len(blobs) == 3


@pytest.mark.skipif(not __import__("heat3d_ext_acc.cars").cars.can_texture(), reason="needs heat3d-ext-ac 0.6.0 or later")
def test_cars_in_their_stand_ins_skins(tmp_path):
    import io

    from PIL import Image

    from heat3d_ext_ac import kn5

    from .kn5_car import car_nodes

    ac = make_ac(tmp_path)
    folder = ac / "content" / "cars" / "ks_mercedes_amg_gt3"
    paint = io.BytesIO()
    Image.new("RGBA", (8, 8), (0, 0, 200, 255)).save(paint, format="PNG")
    skin = io.BytesIO()
    Image.new("RGBA", (8, 8), (200, 0, 0, 255)).save(skin, format="PNG")
    kn5.write(folder / "mercedes_amg_gt3.kn5", car_nodes(12), materials=[("EXT_Carpaint", "ksPerPixel", "paint.png", 0)],
              textures={"paint.png": paint.getvalue()})
    (folder / "skins" / "00_red").mkdir(parents=True)
    (folder / "skins" / "00_red" / "paint.png").write_bytes(skin.getvalue())
    out = tmp_path / "acc.h3dcars"
    r = build(ac, out, only=["mercedes_amg_gt3", "porsche_991_gt3_r"], log=lambda s: None)
    assert r["cars"] == 2
    raw = out.read_bytes()
    assert raw[:8] == b"H3DCARS3"
    header, _ = ac_cars.read_pack(out)
    by = {c["key"]: c for c in header["cars"]}
    merc = by["mercedes_amg_gt3"]
    m = next(x for x in merc["materials"] if x["name"] == "EXT_Carpaint")
    im = merc["images"][m["texture"]]
    with Image.open(io.BytesIO(raw[im["at"] : im["at"] + im["bytes"]])) as pic:
        assert pic.convert("RGB").getpixel((4, 4))[0] > 150  # the skin's red, not the model's blue
    assert all(pc["uvAt"] >= 0 for lod in merc["lods"] for part in lod["parts"] for pc in part["pieces"])
    assert by["porsche_991_gt3_r"]["images"] == []
    build(ac, tmp_path / "flat.h3dcars", only=["mercedes_amg_gt3"], textures=False, log=lambda s: None)
    assert (tmp_path / "flat.h3dcars").read_bytes()[:8] == b"H3DCARS2"


def test_catalogue(tmp_path, capsys):
    install = make_acc(tmp_path)
    out = tmp_path / "catalogue.json"
    assert cli.main(["catalogue", "-o", str(out), "--install", str(install)]) == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert len(doc["cars"]) == len(data.CARS) and {c["class"] for c in doc["cars"]} >= {"GT3", "GT4", "GT2", "CUP"}
    tracks = {t["id"]: t for t in doc["tracks"]}
    assert tracks["spa"]["installed"] and not tracks["kyalami"]["installed"]


def test_paks_report(tmp_path, capsys):
    install = make_acc(tmp_path)
    assert cli.main(["paks", "--json", "--install", str(install)]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["paks"][0]["encryptedIndex"] is True and doc["paks"][0]["version"] == 11


def test_data_tables():
    assert len({c.key for c in data.CARS}) == len(data.CARS) and len({c.number for c in data.CARS}) == len(data.CARS)
    assert data.track_key("Paul_Ricard") == "paul_ricard"
    for c in data.CARS:
        assert c.stand_ins and c.match in ("same", "near")
