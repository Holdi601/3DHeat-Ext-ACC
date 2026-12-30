"""
A glTF 2.0 binary writer for a whole track: named parts (as Assetto Corsa's
writer takes them, textured or in their colour) and instanced kinds.

A kind is one model placed many times - a tree, a bush, a tyre wall piece - as
one node with the standard `EXT_mesh_gpu_instancing` extension: its mesh the
model's finest level, `extras.lods` the meshes of its coarser levels,
`extras.lodDistances` the distance up to which each level but the last is
drawn. Every placement is a translation, a rotation and a size per axis, and
its exact 3 x 4 matrix as `_ROW0`..`_ROW2` (the 3DHeat viewer uses those where
present). A level's shape is one primitive per picture it is drawn in.

Metres, Y up. Pictures are embedded once each and repeat.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Shape:
    """One level of a kind: runs of triangles, each in one picture (or a colour)."""

    positions: np.ndarray  # (n, 3) metres, the model's foot at the origin
    runs: list  # [(faces (m, 3), image index | None, alpha "OPAQUE"/"MASK"/"BLEND", colour rgba)]
    uvs: np.ndarray | None = None


@dataclass
class Kind:
    name: str  # node name, `plants:<map> <model>` or `props:<map> <model>`
    shapes: list  # [Shape], finest first
    rows: np.ndarray  # (n, 3, 4) each placement's matrix, column vectors (rotation and size, then position)
    lod_distances: list | None = None
    labels: list | None = None
    draw_as: str | None = None
    extras: dict = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.rows)


def normals(positions: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    p = positions.astype(np.float64)
    t = triangles.astype(np.int64)
    face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    out = np.zeros_like(p)
    for k in range(3):
        np.add.at(out, t[:, k], face)
    n = np.linalg.norm(out, axis=1, keepdims=True)
    out = np.divide(out, n, out=np.tile([0.0, 1.0, 0.0], (len(p), 1)), where=n > 0)
    return out.astype(np.float32)


def quaternions(r: np.ndarray) -> np.ndarray:
    """Rotation matrices (n, 3, 3), column vectors, as unit quaternions x y z w."""
    r = np.asarray(r, np.float64)
    q = np.zeros((len(r), 4))
    tr = r[:, 0, 0] + r[:, 1, 1] + r[:, 2, 2]
    case = np.stack([tr, r[:, 0, 0], r[:, 1, 1], r[:, 2, 2]], 1).argmax(1)
    for c in range(4):
        s = case == c
        if not s.any():
            continue
        x = r[s]
        if c == 0:
            k = np.sqrt(np.maximum(tr[s] + 1.0, 1e-12)) * 2
            q[s] = np.stack([(x[:, 2, 1] - x[:, 1, 2]) / k, (x[:, 0, 2] - x[:, 2, 0]) / k,
                             (x[:, 1, 0] - x[:, 0, 1]) / k, 0.25 * k], 1)
        elif c == 1:
            k = np.sqrt(np.maximum(1.0 + x[:, 0, 0] - x[:, 1, 1] - x[:, 2, 2], 1e-12)) * 2
            q[s] = np.stack([0.25 * k, (x[:, 0, 1] + x[:, 1, 0]) / k, (x[:, 0, 2] + x[:, 2, 0]) / k,
                             (x[:, 2, 1] - x[:, 1, 2]) / k], 1)
        elif c == 2:
            k = np.sqrt(np.maximum(1.0 + x[:, 1, 1] - x[:, 0, 0] - x[:, 2, 2], 1e-12)) * 2
            q[s] = np.stack([(x[:, 0, 1] + x[:, 1, 0]) / k, 0.25 * k, (x[:, 1, 2] + x[:, 2, 1]) / k,
                             (x[:, 0, 2] - x[:, 2, 0]) / k], 1)
        else:
            k = np.sqrt(np.maximum(1.0 + x[:, 2, 2] - x[:, 0, 0] - x[:, 1, 1], 1e-12)) * 2
            q[s] = np.stack([(x[:, 0, 2] + x[:, 2, 0]) / k, (x[:, 1, 2] + x[:, 2, 1]) / k, 0.25 * k,
                             (x[:, 1, 0] - x[:, 0, 1]) / k], 1)
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).astype(np.float32)


def trs(rows: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Translation, rotation (quaternion) and size per axis nearest to each 3 x 4 matrix."""
    a = rows[:, :, :3].astype(np.float64)
    scale = np.linalg.norm(a, axis=1)  # the length of each column
    scale = np.where(scale > 1e-9, scale, 1.0)
    rot = a / scale[:, None, :]
    flip = np.linalg.det(rot) < 0
    if flip.any():
        rot[flip, :, 0] *= -1
        scale[flip, 0] *= -1
    return rows[:, :, 3].astype(np.float32), quaternions(rot), scale.astype(np.float32)


def write(path: str | Path, parts: list, *, images: list[tuple[bytes, str]] | None = None,
          kinds: list[Kind] | None = None, extras: dict | None = None) -> int:
    """
    Write the parts (Assetto Corsa writer's `Part`s: name, positions, triangles,
    colour, uvs, image, alpha, cutoff) and the kinds; returns the bytes
    written. Parts of one name are one node, a primitive each; empty parts
    are left out. An untextured primitive carries its colour as COLOR_0.
    """
    images = images or []
    kinds = kinds or []
    blob = bytearray()
    views, accessors, meshes, nodes, materials, textures = [], [], [], [], [], []
    material_of: dict[tuple, int] = {}
    texture_of: dict[int, int] = {}

    def add(data: bytes, target: int | None) -> int:
        while len(blob) % 4:
            blob.append(0)
        view = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
        if target:
            view["target"] = target
        blob.extend(data)
        views.append(view)
        return len(views) - 1

    def accessor(data: np.ndarray, ctype: int, kind: str, target: int | None = 34962, **more) -> int:
        accessors.append({"bufferView": add(np.ascontiguousarray(data).tobytes(), target), "componentType": ctype,
                          "count": int(len(data) if data.ndim > 1 else data.size), "type": kind, **more})
        return len(accessors) - 1

    def material(image, alpha, cutoff, colour, name) -> int:
        key = (image, alpha, round(cutoff, 3), None if image is not None else tuple(round(c, 4) for c in colour))
        if key in material_of:
            return material_of[key]
        pbr: dict = {"metallicFactor": 0.0, "roughnessFactor": 0.9, "baseColorFactor": [1.0, 1.0, 1.0, float(colour[3])]}
        if image is not None:
            if image not in texture_of:
                textures.append({"source": image, "sampler": 0})
                texture_of[image] = len(textures) - 1
            pbr["baseColorTexture"] = {"index": texture_of[image]}
        m: dict = {"name": name, "pbrMetallicRoughness": pbr, "doubleSided": True}
        if alpha == "MASK" and image is not None:
            m.update(alphaMode="MASK", alphaCutoff=float(cutoff))
        elif alpha == "BLEND":
            m["alphaMode"] = "BLEND"
        materials.append(m)
        material_of[key] = len(materials) - 1
        return material_of[key]

    def primitive(pos, tri, uvs, image, alpha, cutoff, colour, name, nor=None) -> dict:
        pos = np.ascontiguousarray(pos, dtype=np.float32)
        tri = np.ascontiguousarray(tri, dtype=np.uint32)
        if nor is None or len(nor) != len(pos) or not np.isfinite(nor).all():
            nor = normals(pos, tri)
        a_pos = accessor(pos, 5126, "VEC3", min=pos.min(axis=0).tolist(), max=pos.max(axis=0).tolist())
        packed = np.zeros((len(nor), 4), dtype=np.int8)
        packed[:, :3] = np.clip(np.round(nor * 127.0), -127, 127)
        a_nor = accessor(packed, 5120, "VEC3", normalized=True)
        views[-1]["byteStride"] = 4
        a_idx = accessor(tri.reshape(-1), 5125, "SCALAR", 34963)
        attributes = {"POSITION": a_pos, "NORMAL": a_nor}
        textured = image is not None and uvs is not None and image < len(images)
        if textured:
            attributes["TEXCOORD_0"] = accessor(np.asarray(uvs, np.float32), 5126, "VEC2")
        else:
            rgba = np.clip(np.round(np.asarray(colour, dtype=np.float64) * 255), 0, 255).astype(np.uint8)
            attributes["COLOR_0"] = accessor(np.tile(rgba, (len(pos), 1)), 5121, "VEC4", normalized=True)
        return {"attributes": attributes, "indices": a_idx,
                "material": material(image if textured else None, alpha if textured else
                                     ("BLEND" if alpha == "BLEND" else "OPAQUE"), cutoff, colour, name)}

    by_name: dict[str, list[dict]] = {}
    order: list[str] = []
    for part in parts:
        if len(part.positions) == 0 or len(part.triangles) == 0:
            continue
        prim = primitive(part.positions, part.triangles, part.uvs, part.image, part.alpha, part.cutoff, part.colour,
                         part.material or part.name, part.normals)
        if part.name not in by_name:
            by_name[part.name] = []
            order.append(part.name)
        by_name[part.name].append(prim)
    for name in order:
        meshes.append({"name": name, "primitives": by_name[name]})
        nodes.append({"name": name, "mesh": len(meshes) - 1})

    kind_nodes = []
    for kind in kinds:
        if kind.count == 0 or not kind.shapes:
            continue
        mesh_ids = []
        for level, shape in enumerate(kind.shapes):
            prims = []
            for faces, image, alpha, colour in shape.runs:
                if len(faces) == 0:
                    continue
                used = np.unique(faces)
                remap = np.full(len(shape.positions), -1, np.int64)
                remap[used] = np.arange(len(used))
                prims.append(primitive(shape.positions[used], remap[faces], None if shape.uvs is None else shape.uvs[used],
                                       image, alpha, 0.33, colour, kind.name))
            if not prims:
                break
            meshes.append({"name": f"{kind.name} lod{level}", "primitives": prims})
            mesh_ids.append(len(meshes) - 1)
        if not mesh_ids:
            continue
        rows = np.asarray(kind.rows, np.float32)
        t, q, s = trs(rows)
        fields = {"TRANSLATION": accessor(t, 5126, "VEC3", None), "ROTATION": accessor(q, 5126, "VEC4", None),
                  "SCALE": accessor(s, 5126, "VEC3", None)}
        for i in range(3):
            fields[f"_ROW{i}"] = accessor(np.ascontiguousarray(rows[:, i, :]), 5126, "VEC4", None)
        height = float(max(0.0, (kind.shapes[0].positions[:, 1].max() * np.abs(s[:, 1])).max()))
        ex: dict = {"kind": kind.name.split(":", 1)[0], "lods": mesh_ids[1:], "height": round(height, 2), **kind.extras}
        if kind.lod_distances and len(mesh_ids) > 1:
            ex["lodDistances"] = [round(float(d), 1) for d in kind.lod_distances[: len(mesh_ids) - 1]]
        if kind.labels:
            ex["levels"] = kind.labels[: len(mesh_ids)]
        if kind.draw_as:
            ex["drawAs"] = kind.draw_as
        nodes.append({"name": kind.name, "mesh": mesh_ids[0], "extensions": {"EXT_mesh_gpu_instancing": {"attributes": fields}},
                      "extras": ex})
        kind_nodes.append(len(nodes) - 1)

    used_images = sorted(texture_of)
    image_index = {i: k for k, i in enumerate(used_images)}
    for tx in textures:
        tx["source"] = image_index[tx["source"]]
    image_docs = []
    for i in used_images:
        data, mime = images[i]
        image_docs.append({"bufferView": add(data, None), "mimeType": mime})
    while len(blob) % 4:
        blob.append(0)
    doc: dict = {
        "asset": {"version": "2.0", "generator": "3DHeat ACC"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
        "extensionsUsed": ["KHR_mesh_quantization"] + (["EXT_mesh_gpu_instancing"] if kind_nodes else []),
        "extensionsRequired": ["KHR_mesh_quantization"],
    }
    if textures:
        doc["textures"] = textures
        doc["images"] = image_docs
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    if extras:
        doc["asset"]["extras"] = extras
        doc["extras"] = extras
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob))
    out += struct.pack("<II", len(text), 0x4E4F534A) + text
    out += struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(out)
    return len(out)
