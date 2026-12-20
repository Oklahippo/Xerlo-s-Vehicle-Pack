# SPDX-License-Identifier: GPL-3.0-only
"""Shared Blockbench geometry conversion for XVP."""
import json
import numpy as np


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf8")


def pivot(xyz):
    x, y, z = xyz
    return [-x, y, z]


def cube(e):
    low, high = e["from"], e["to"]
    result = dict(origin=[-high[0], *low[1:]],
                  size=[round(b - a, 6) for a, b in zip(low, high)], uv={})
    for name, face in e["faces"].items():
        if face.get("texture") is None:
            continue
        u, v, right, bottom = face["uv"]
        if name in ("up", "down"):
            u, v, right, bottom = right, bottom, u, v
        result["uv"][name] = dict(uv=[u, v], uv_size=[right - u, bottom - v])
    if any(e.get("rotation", [])):
        x, y, z = e["rotation"]
        result.update(rotation=[-x, -y, z], pivot=pivot(e["origin"]))
    return result


def mesh(bone, e, width, height, atlas_offset=0):
    assert not any(e.get("rotation", []))
    out = bone.setdefault("poly_mesh", dict(normalized_uvs=True, positions=[], normals=[], uvs=[], polys=[]))
    indices = {}
    for key, offset in e["vertices"].items():
        indices[key] = len(out["positions"])
        out["positions"].append(pivot((np.array(e["origin"]) + offset).round(6).tolist()))
    for f in e["faces"].values():
        keys = f["vertices"][::-1]
        a, b, c = [np.array(out["positions"][indices[k]]) for k in keys[:3]]
        normal = np.cross(b - a, c - a)
        normal /= np.linalg.norm(normal)
        out["normals"].append(normal.round(6).tolist())
        poly = []
        for key in keys:
            u, v = f["uv"][key]
            poly.append([indices[key], len(out["normals"]) - 1, len(out["uvs"])])
            out["uvs"].append([(u + atlas_offset) / width, 1 - v / height])
        out["polys"].append(poly)
