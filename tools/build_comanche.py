# SPDX-License-Identifier: GPL-3.0-only
"""Convert the RAH-66 Blockbench source using NumPy, Pillow and JDK 17."""
import base64
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from bedrock_parts import cube, mesh, pivot, save
from bake_vehicle_light import BASELINE, bake

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
source = json.loads((ROOT / "art/rah_66/RAH-66_Comanche.bbmodel").read_bytes())
groups = {g["uuid"]: g for g in source["groups"]}
elements = {e["uuid"]: e for e in source["elements"]}
origins = {g["name"]: np.array(g["origin"]) for g in groups.values()}
bones = [dict(name="root", pivot=[0, 0, 0])]
tracks = []
names = {"RAH66": "base", "gun_yaw": "turret", "gun_pitch": "barrel"}
weapons = {"DriverMissile": [], "Rocket": [], "AirMissile": []}


def read_tracks():
    for clip in source["animations"]:
        action = clip["name"]
        if action not in ("gear_open", "bay_open", "canopy_open", "cannon_deploy"):
            continue
        for animator in clip["animators"].values():
            key = animator["name"]
            for channel in ("rotation", "position"):
                frames = sorted([f for f in animator["keyframes"] if f["channel"] == channel],
                                key=lambda f: f["time"])
                if not frames:
                    continue
                assert all(f["interpolation"] == "linear" for f in frames)
                name = names.setdefault(key, "move_" + key)
                tracks.append(dict(bone=name, action=action, rotate=channel == "rotation", frames=[
                    [round(f["time"] * 20, 5), *(float(f["data_points"][0][a]) for a in "xyz")]
                    for f in frames]))


def end(key):
    return np.array(next(t["frames"][-1][1:] for t in tracks if t["bone"] == names[key]))


def deployed_point(key, side):
    door, rack = "bay_door_" + side, "rack_" + side
    center = origins[door]
    point = origins[key] + end(rack) - center
    for axis, angle in enumerate(np.radians(end(door))):
        i, j = (axis + 1) % 3, (axis + 2) % 3
        c, s = np.cos(angle), np.sin(angle)
        point[i], point[j] = c * point[i] - s * point[j], s * point[i] + c * point[j]
    return point + center


def hardpoints():
    for i in range(19):
        for side in "LR":
            for weapon, prefix, key, muzzle in (
                    ("DriverMissile", "at", f"Hellfire_{side}_{i+1}", 13.16),
                    ("Rocket", "rocket", f"Hydra_{side}_{i+1:02}", 21.44),
                    ("AirMissile", "air", "Stinger_" + side, 22.624)):
                if key not in origins or key in names:
                    continue
                points = weapons[weapon]
                names[key] = "move_" + prefix + str(len(points))
                x, y, _ = deployed_point(key, side) if prefix == "at" else origins[key]
                points.append(np.round(np.array([-x, y, muzzle]) / 16, 6).tolist())


def walk(node, parent):
    group = groups[node["uuid"]]
    key = group["name"]
    assert not any(group["rotation"])
    name = names.get(key, "move_" + key if key in ("main_rotor", "fenestron") else key)
    bone = dict(name=name, parent=parent, pivot=pivot(group["origin"]))
    bones.append(bone)
    pane = dict(name="move_pane_" + key, parent=name, pivot=bone["pivot"])
    for child in node["children"]:
        if isinstance(child, dict):
            walk(child, name)
            continue
        e = elements[child]
        material, = {f["texture"] for f in e["faces"].values()}
        if e["name"] == "combiner":
            bones.append(dict(name="move_hud_" + key, parent=name, pivot=pivot(e["origin"]), cubes=[cube(e)]))
        elif e["type"] == "mesh":
            mesh(pane if material else bone, e, 1024, 512, material * 512)
        else:
            assert material == 0
            bone.setdefault("cubes", []).append(cube(e))
    if "poly_mesh" in pane:
        bones.append(pane)


read_tracks()
hardpoints()
walk(source["outliner"][0], "root")
description = dict(identifier="geometry.rah_66", texture_width=1024, texture_height=512,
                   visible_bounds_width=18, visible_bounds_height=8, visible_bounds_offset=[0, 2, 0])
save(BASELINE / "models/bedrock/vehicle/rah_66.geo.json",
     {"format_version": "1.12.0", "minecraft:geometry": [dict(description=description, bones=bones)]})
save(ASSETS / "poses/rah_66.json", tracks)
with tempfile.TemporaryDirectory() as tmp:
    layers = []
    for i, texture in enumerate(source["textures"]):
        path = Path(tmp) / f"{i}.png"
        path.write_bytes(base64.b64decode(texture["source"].split(",")[1]))
        layers.append(path)
    subprocess.run(["java", ROOT / "tools/ComancheAtlas.java", *layers,
                    BASELINE / "textures/bedrock/vehicle/rah_66.png"], check=True)
for variant in ("rah_66", "comanche_beast"):
    bake(variant, BASELINE, ASSETS)

definition = ROOT / "src/main/resources/data/xvp/sbw/vehicles/comanche_beast.json"
data = json.loads(definition.read_bytes())
for key, points in weapons.items():
    weapon = data["Weapons"][key]
    weapon["Magazine"] = len(points)
    weapon["ShootPos"]["Positions"] = points
    weapon["ShootPos"]["ShootPositionForHud"] = [0, 1.2, 5.34]
definition.write_text(json.dumps(data, ensure_ascii=False, indent=2) + chr(10), encoding="utf8")
definition = definition.with_name("rah_66.json")
for key in ("Rocket", "AirMissile"):
    del data["Weapons"][key]
for seat in data["Seats"]:
    seat["Weapons"] = [key for key in seat["Weapons"] if key in data["Weapons"]]
wing, = [box for box in data["OBB"] if box["Size"][0] == 2.565]
data["OBB"].remove(wing)
definition.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")

