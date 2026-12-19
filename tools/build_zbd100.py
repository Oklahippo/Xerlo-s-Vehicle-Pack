# SPDX-License-Identifier: GPL-3.0-only
"""Convert the ZBD100 R4 project, including its animation tracks. Requires numpy."""
import base64
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
source = json.loads((ROOT / "art/zbd_100/ZBD100_R4.bbmodel").read_bytes())
groups = {g["uuid"]: g for g in source["groups"]}
elements = {e["uuid"]: e for e in source["elements"]}
width, height = (source["resolution"][key] for key in ("width", "height"))
bones = []
poses = {}
track_parts = {}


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


def mesh(bone, e):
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
            out["uvs"].append([u / width, 1 - v / height])
        out["polys"].append(poly)


for clip in source["animations"]:
    action = clip["name"].split(".")[-1]
    if action not in ("crew_open", "ramp_open", "vls_open", "drone_deploy", "recoil", "coax"):
        continue
    for animator in clip["animators"].values():
        if not animator.get("keyframes"):
            continue
        frames = sorted(animator["keyframes"], key=lambda k: k["time"])
        channel = frames[0]["channel"]
        assert all(k["channel"] == channel for k in frames)
        poses[animator["name"]] = dict(action=action, rotate=channel == "rotation", frames=[
            [round(k["time"] * 20, 4), *(float(k["data_points"][0][axis]) for axis in "xyz")]
            for k in frames])


def walk(node, parent=None):
    group = groups[node["uuid"]]
    key = group["name"]
    if key.startswith("track_"):
        for child in node["children"]:
            part = elements[child]
            track_parts.setdefault(part["name"], part)
        return
    name = {"hull": "base", "elevation": "barrel"}.get(key, key.replace("wheel_", "wheel"))
    if key.startswith("munition_"):
        name = "move_round" + str(int(key[-2:]) - 1)
    elif key in poses or key in ("drone_L", "drone_R"):
        name = "move_" + key
    bone = dict(name=name, pivot=pivot(group["origin"]))
    if parent:
        bone["parent"] = "base" if key in ("interior", "drones", "turret") else parent
    bones.append(bone)
    for child in node["children"]:
        if isinstance(child, dict):
            walk(child, name)
        else:
            e = elements[child]
            if e["type"] == "mesh":
                mesh(bone, e)
            else:
                bone.setdefault("cubes", []).append(cube(e))


def link(part, x, y, z, w, h, length):
    result = cube(track_parts[part])
    result.pop("rotation", None)
    result.pop("pivot", None)
    result.update(origin=[x - w / 2, y - h / 2, z - length / 2], size=[w, h, length])
    return result


for node in source["outliner"]:
    walk(node)
for side, x in (("L", 21.04349), ("R", -21.04349)):
    y, z = 17.4, -44.85
    for index in range(40):
        bones.append(dict(name=f"trackMov{side}{index}", parent="root", pivot=[x, y, z],
                          cubes=[link("belt", x, y, z, 7.18, 1.05, 6),
                                 link("cleat", x, y + .16, z, 7.32, .98, 3.6)]))


def export(path, model):
    description = dict(identifier="geometry." + path.split("/")[-1], texture_width=width,
                       texture_height=height, visible_bounds_width=12,
                       visible_bounds_height=6, visible_bounds_offset=[0, 1.5, 0])
    save(ASSETS / f"models/bedrock/{path}.geo.json",
         {"format_version": "1.12.0", "minecraft:geometry": [dict(description=description, bones=model)]})


export("vehicle/zbd_100", bones)
save(ASSETS / "poses/zbd_100.json", poses)
(ASSETS / "textures/bedrock/vehicle/zbd_100.png").write_bytes(
    base64.b64decode(source["textures"][0]["source"].split(",", 1)[1]))
save(ASSETS / "sbw/vehicles/zbd_100.json", dict(Models=[dict(
    Model="xvp:models/bedrock/vehicle/zbd_100.geo.json",
    Texture="xvp:textures/bedrock/vehicle/zbd_100.png")]))

# The projectile renderer expects its origin at the centre and its nose along -Z.
for key, path, angle, offset in (("move_round0", "loitering_munition", -90, 10),
                                 ("move_drone_L", "heavy_drone", 0, 7)):
    base = next(b for b in bones if b["name"] == key)
    x, y, z = base["pivot"]
    model = [dict(name="root", pivot=[0, 0, 0], rotation=[angle, 0, 0])]
    included = set()
    for b in bones:
        if b["name"] != key and b.get("parent") not in included:
            continue
        included.add(b["name"])
        copy = json.loads(json.dumps(b))
        if b == base:
            copy["parent"] = "root"
        for obj in [copy, *copy.get("cubes", [])]:
            for field in ("origin", "pivot"):
                if field in obj:
                    obj[field] = [round(t - d, 6) for t, d in zip(obj[field], (x, y + offset, z))]
        for point in copy.get("poly_mesh", {}).get("positions", []):
            point[:] = [round(t - d, 6) for t, d in zip(point, (x, y + offset, z))]
        model.append(copy)
    export("projectile/" + path, model)

# SwarmDroneEntity requires a looping animation on both local and BVR client replicas.
rotors = {}
for corner, sign in (("BL", 1), ("BR", -1), ("FL", -1), ("FR", 1)):
    name = "prop_L_" + corner
    if name in poses:
        name = "move_" + name
    rotors[name] = dict(rotation={"0.0": [0, 0, 0], "1.0": [0, sign * 1440, 0]})
save(ASSETS / "animations/bedrock/projectile/heavy_drone.animation.json", {
    "format_version": "1.8.0",
    "animations": {"animation.projectile.idle": dict(animation_length=1.0, loop=True, bones=rotors)}
})
