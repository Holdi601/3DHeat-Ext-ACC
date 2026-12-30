"""The track scenery path: archive key, frame, material pictures, instanced kinds and the file they go into."""

from __future__ import annotations

import json
import struct

import numpy as np
import pytest

from heat3d_ext_acc import glbscene, scenery


def _doc(path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20 : 20 + n])


def test_key_from_argument_environment_and_file(tmp_path, monkeypatch):
    hexkey = "ab" * 32
    monkeypatch.delenv("HEAT3D_ACC_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert scenery.find_key() is None
    assert scenery.find_key("0x" + hexkey) == bytes.fromhex(hexkey)
    f = tmp_path / "k.txt"
    f.write_text("0x" + hexkey + "\n")
    assert scenery.find_key(str(f)) == bytes.fromhex(hexkey)
    monkeypatch.setenv("HEAT3D_ACC_KEY", hexkey)
    assert scenery.find_key() == bytes.fromhex(hexkey)
    monkeypatch.delenv("HEAT3D_ACC_KEY")
    scenery.key_file().parent.mkdir(parents=True)
    scenery.key_file().write_text(hexkey)
    assert scenery.find_key() == bytes.fromhex(hexkey)
    with pytest.raises(ValueError):
        scenery.find_key("abcd")


def test_unreal_centimetres_become_the_lines_frame():
    """Unreal (x forward, y right, z up, cm) -> the racing line's frame (metres, y up): (x, z, y) / 100."""
    assert np.allclose(scenery.to_world(np.array([[100.0, 200.0, 300.0, 1.0]])), [[1.0, 3.0, 2.0]])


def test_placement_rows_put_a_shape_where_unreal_puts_the_model():
    rng = np.random.default_rng(3)
    m = np.eye(4)
    yaw = np.radians(30)
    m[:3, :3] = np.array([[np.cos(yaw), np.sin(yaw), 0], [-np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]) * 2.5
    m[3, :3] = (1000.0, -500.0, 250.0)
    v_ue = rng.normal(size=(5, 3)) * 100
    want = scenery.to_world(np.c_[v_ue, np.ones(5)] @ m)
    rows = scenery.placement_rows(m[None])[0]
    shape = scenery.to_world(np.c_[v_ue, np.ones(5)])  # the shape in metres, y up
    got = shape @ rows[:, :3].T + rows[:, 3]
    assert np.allclose(got, want)


def test_lod_distances_from_screen_sizes():
    d = scenery.lod_distances(2.0, [1.0, 0.3, 0.1, 0, 0, 0, 0, 0], 4)
    assert d[0] == pytest.approx(2.0 * scenery.COT30 / 0.3)
    assert d[1] == pytest.approx(2.0 * scenery.COT30 / 0.1)
    assert d[2] == pytest.approx(2.0 * scenery.COT30 / 0.05)  # no size: half the one before
    assert scenery.lod_distances(2.0, [1.0] * 8, 1) is None


def test_colour_picture_choice():
    pick = scenery.pick_colour_texture
    assert pick({"Global_NM": "/G/curbs_NM.curbs_NM", "albedo": "/G/curbs.curbs", "wetmask": "/G/w.w"}, []) == "/G/curbs.curbs"
    assert pick({"BaseAsphalt": "/G/Roads_work.Roads_work"}, []) == "/G/Roads_work.Roads_work"
    assert pick({}, ["/E/DefaultDiffuse.DefaultDiffuse", "/G/DeferredDecal_Dirt.DeferredDecal_Dirt", "/G/box1.box1"]) == "/G/box1.box1"
    assert pick({}, ["/E/default_AO.default_AO", "/G/OrangePeel_Nor_S.OrangePeel_Nor_S"]) == ""
    assert pick({}, ["/G/metals1.metals1"]) == "/G/metals1.metals1"
    assert pick({"map_texture (R=metal - G=rough - B=AO)": "/G/x_MAP.x_MAP", "Albedo_texture": "/G/grilles.grilles"}, []) \
        == "/G/grilles.grilles"


def test_categories():
    assert scenery.category("/Game/tracks/x/kerb_new") == "ground:kerbs"
    assert scenery.category("/Game/x/mesh", "/Game/x/grail_new.grail_new") == "structure:barriers"
    assert scenery.category("/Game/x/NewAsphalt12") == "ground:road"
    assert scenery.category("/Game/x/houses1") == "structure:objects"


def test_file_with_textured_parts_and_instanced_kinds(tmp_path):
    from heat3d_ext_ac import glb as acglb

    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1]], np.float32)
    tri = np.array([[0, 1, 2]], np.uint32)
    jpeg = (b"\xff\xd8\xff\xe0fake", "image/jpeg")
    parts = [acglb.Part("ground:road", pos, tri, (1, 1, 1, 1), uvs=pos[:, :2], image=0),
             acglb.Part("structure:objects", pos, tri, (0.5, 0.5, 0.5, 1.0))]
    fine = glbscene.Shape(pos, [(tri, 0, "MASK", (1, 1, 1, 1))], pos[:, :2])
    coarse = glbscene.Shape(pos, [(tri, None, "OPAQUE", (0.2, 0.4, 0.2, 1))])
    rows = np.zeros((2, 3, 4), np.float32)
    rows[:, :, :3] = np.eye(3) * 2
    rows[:, :, 3] = [[10, 0, 0], [20, 0, 5]]
    kind = glbscene.Kind("plants:spa tree", [fine, coarse], rows, lod_distances=[35.0], labels=["lod0", "lod1"],
                         extras={"lodDistanceSource": "game"})
    out = tmp_path / "t.glb"
    glbscene.write(out, parts, images=[jpeg], kinds=[kind], extras={"track": "spa"})
    doc = _doc(out)
    names = [n["name"] for n in doc["nodes"]]
    assert names == ["ground:road", "structure:objects", "plants:spa tree"]
    tree = doc["nodes"][2]
    assert tree["extras"]["lods"] == [tree["mesh"] + 1] and tree["extras"]["lodDistances"] == [35.0]
    assert tree["extras"]["height"] == 0.0 and tree["extras"]["lodDistanceSource"] == "game"
    attrs = tree["extensions"]["EXT_mesh_gpu_instancing"]["attributes"]
    assert set(attrs) == {"TRANSLATION", "ROTATION", "SCALE", "_ROW0", "_ROW1", "_ROW2"}
    assert doc["accessors"][attrs["SCALE"]]["count"] == 2
    fine_prim = doc["meshes"][tree["mesh"]]["primitives"][0]
    assert "TEXCOORD_0" in fine_prim["attributes"]
    assert doc["materials"][fine_prim["material"]]["alphaMode"] == "MASK"
    assert "EXT_mesh_gpu_instancing" in doc["extensionsUsed"] and "EXT_mesh_gpu_instancing" not in doc["extensionsRequired"]
    assert len(doc["images"]) == 1


def test_trs_of_the_rows():
    rows = np.zeros((1, 3, 4), np.float32)
    c, s = np.cos(0.5), np.sin(0.5)
    rows[0, :, :3] = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ np.diag([2, 3, 4])
    rows[0, :, 3] = (1, 2, 3)
    t, q, sc = glbscene.trs(rows)
    assert np.allclose(t[0], (1, 2, 3)) and np.allclose(sc[0], (2, 3, 4), atol=1e-5)
    assert np.allclose(np.abs(q[0]), (0, np.sin(0.25), 0, np.cos(0.25)), atol=1e-5)


def test_course_without_a_key_is_the_lines_road(tmp_path, monkeypatch):
    """No key: the course is what it was (road strip, line, start), and the card says why."""
    from heat3d_ext_acc import course

    from .fixtures import make_acc

    monkeypatch.delenv("HEAT3D_ACC_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "nokeys"))
    install = make_acc(tmp_path)
    track = course.all_tracks(install)[0]
    model, card = course.write(track, tmp_path / "out", install=install, key=None)
    doc = _doc(model)
    assert {n["name"] for n in doc["nodes"]} >= {"ground:road", "line:racing"}
    info = json.loads(card.read_text())
    assert "no archive key" in info["scenery"]["note"]


def test_helpers_and_the_floating_track_map_are_left_out():
    skip = scenery.SKIP_MESH.search
    for path in ("/Game/tracks/spa/materials/spa-TrackMap.spa-TrackMap", "/Game/tracks/cota/static_mesh/cota-trackmap.x",
                 "/Engine/BasicShapes/Plane.Plane", "/Game/TrackActors/assets/SM_PlayerStart.SM_PlayerStart",
                 "/Game/Maps/HLOD/Spa_0_HLOD.x", "/Game/tracks/spa/physics/01ASPH.x"):
        assert skip(path), path
    for path in ("/Game/tracks/spa/materials/grandstand2.grandstand2", "/Game/tracks/common/props/barriers/type_A.type_A"):
        assert not skip(path), path


def test_without_a_key_a_course_with_scenery_is_kept(tmp_path, monkeypatch):
    """The bare road never replaces a course that holds the track's scenery."""
    import json
    from types import SimpleNamespace

    from heat3d_ext_acc import course, standalone_spec

    wrote = []
    monkeypatch.setattr(course, "find_track", lambda install, name: SimpleNamespace(key="ring"))
    monkeypatch.setattr(course, "write", lambda track, out, **k: wrote.append(k["key"]) or [])
    monkeypatch.setattr(scenery, "find_key", lambda *a: None)
    run = lambda: standalone_spec._extract(tmp_path, SimpleNamespace(id="ring"), tmp_path, print)  # noqa: E731
    courses = tmp_path / "courses"
    courses.mkdir()
    (courses / "ring.glb").write_bytes(b"glTF")
    (courses / "ring.course.json").write_text(json.dumps({"scenery": {"placements": 3}}))
    with pytest.raises(RuntimeError, match="kept as it is"):
        run()
    assert wrote == []
    (courses / "ring.course.json").write_text(json.dumps({"scenery": {"note": "no archive key"}}))
    run()
    monkeypatch.setattr(scenery, "find_key", lambda *a: b"k" * 32)
    (courses / "ring.course.json").write_text(json.dumps({"scenery": {"placements": 3}}))
    run()
    assert wrote == [None, b"k" * 32]
