"""Export KF51 v4 with the XVP track and optics palette."""
import base64
import io
import json
from pathlib import Path
import numpy as np
from PIL import Image
from bedrock_parts import cube, mesh, pivot, save

ROOT = Path(__file__).resolve().parents[1]
ASSETS = globals().get("EXPORT_ROOT", ROOT / "src/main/resources/assets/xvp")
source = json.loads((ROOT / "art/kf51/KF51_Panther_v4.bbmodel").read_bytes())
groups = {group["uuid"]: group for group in source["groups"]}
elements = {part["uuid"]: part for part in source["elements"]}
width, height = (source["resolution"][key] for key in ("width", "height"))
names = {"hull": "base", "mantlet": "barrel", "barrel": "gun_tube",
         "rcws_yaw": "passengerWeaponStationYaw", "rcws_pitch": "passengerWeaponStationPitch"}
tracks = []
bones = []
for clip in source["animations"]:
    action = clip["name"].split(".")[-1]
    if action not in ("reload", "launcher_deploy", "hatches_open"):
        continue
    for animator in clip["animators"].values():
        frames = sorted(animator["keyframes"], key=lambda frame: frame["time"])
        if not frames:
            continue
        key = animator["name"]
        names[key] = "move_" + key
        rotate = frames[0]["channel"] == "rotation"
        tracks.append(dict(bone=names[key], action=action, rotate=rotate, frames=[
            [round(frame["time"] * 20, 4), *(float(frame["data_points"][0][axis]) for axis in "xyz")]
            for frame in frames]))


def bone(name, parent, center):
    result = dict(name=name, pivot=pivot(center))
    if parent:
        result["parent"] = parent
    bones.append(result)
    return result


def belts(side, parts):
    shoe = parts[0]
    center = shoe["origin"][0]
    links = []
    for span, thick, length, offset, tile in ((9.76, 1.12, 6, 0, 32), (9.9, 1.04, 3.6, .22, 64)):
        link = cube(shoe)
        link["origin"] = [-center - span / 2, 19.04 + offset - thick / 2, -52.24 - length / 2]
        link["size"] = [span, thick, length]
        for face in link["uv"].values():
            face.update(uv=[tile + 4, 476], uv_size=[20, 20])
        links.append(link)
    for index in range(40):
        bone(f"trackMov{side}{index}", "root", [shoe["origin"][0], 19.04, -52.24])["cubes"] = links


PANEL_TONES = {
    "arrow": -3, "wedge": -2, "shoulder": -1, "belt": -1, "haunch": -1,
    "magazine": -1, "aft": -2, "roof strip": -1, "roof bridge": -1,
    "roof hatch": 2, "hatch plate": 1, "hatch rim": -5, "cover": -3,
    "mantlet shield": -4, "sight hood": 1, "shoulder spine": -2,
    "antenna plinth": -4, "bearing": -5, "ring": -3, "crown plate": 2,
    "power deck": -2, "rear deck": -2, "deck cover": 1, "access": -4,
    "glacis": -1, "glacis segment": 1, "fender": -2, "apron": -2,
}


def shade_panel(part):
    tone = PANEL_TONES.get(part["name"])
    if tone is None:
        return
    for side, face in part["faces"].items():
        coords = face["uv"]
        if part["type"] == "mesh":
            if not all(0 < point[1] < 32 and point[0] < 256 for point in coords.values()):
                continue
            vertices = np.array([part['vertices'][key] for key in face['vertices']])
            normal = np.cross(vertices, np.roll(vertices, -1, axis=0)).sum(axis=0)
            if normal[1] <= .3 * np.linalg.norm(normal):
                continue
            material = int(min(point[0] for point in coords.values()) // 32)
            level = tone - (1 if material == 1 else 4)
            start = 208 + 16 * (max(-8, level) + 8)
            for point in coords.values():
                point[:] = [start + 3 + point[0] % 32 / 3.2, 451 + point[1] / 3.2]
        elif side == "up" and 0 < coords[1] < 32 and coords[0] < 256:
            start = 208 + 16 * (tone + 8)
            face["uv"] = [start + 3, 451, start + 13, 461]


def walk(node, parent=None):
    group = groups[node["uuid"]]
    key = group["name"]
    name = names.get(key, key)
    parts = [elements[item] for item in node["children"] if isinstance(item, str)]
    if key.startswith("belt_"):
        belts(key[-1], parts)
        return
    body = bone(name, "base" if key == "turret" else parent, group["origin"])
    wheels = {}
    rounds = {}
    for part in parts:
        dest = body
        label = part["name"]
        if label == "service port":
            continue
        if not globals().get("UNSHADED", False):
            shade_panel(part)
        if label in ("sensor", "periscope", "rear glass", "vision block", "thermal",
                     "range optic", "objective", "optic A", "optic B", "tube mouth"):
            for face in part["faces"].values():
                if label == "sensor" or face["uv"][1] >= 244:
                    face["uv"] = [194, 34, 222, 62] if label == "tube mouth" else [4, 476, 24, 496]
        if key.startswith("running_") and label.startswith(("tire ", "wheel ", "sprocket ", "drive axle")):
            center = part["origin"][2]
            if center not in wheels:
                assert label.startswith("tire ")
                wheels[center] = bone(f"wheel{key[-1]}{len(wheels)}", "root", part["origin"])
            dest = wheels[center]
        if key == "launcher" and label in ("round", "ogive", "band"):
            center = tuple(part["origin"][:2])
            if center not in rounds:
                rounds[center] = bone(f"move_round{len(rounds)}", name, part["origin"])
            dest = rounds[center]
        if part["type"] == "mesh":
            mesh(dest, part, width, height)
        else:
            dest.setdefault("cubes", []).append(cube(part))
    for child in node["children"]:
        if isinstance(child, dict):
            walk(child, name)


for root in source["outliner"]:
    walk(root)
description = dict(identifier="geometry.kf51", texture_width=width, texture_height=height,
                   visible_bounds_width=16, visible_bounds_height=6, visible_bounds_offset=[0, 1.5, 0])
save(ASSETS / "models/bedrock/vehicle/kf51.geo.json", {
    "format_version": "1.12.0", "minecraft:geometry": [dict(description=description, bones=bones)]})
save(ASSETS / "poses/kf51.json", tracks)
save(ASSETS / "sbw/vehicles/kf51.json", {"Models": [{
    "Model": "xvp:models/bedrock/vehicle/kf51.geo.json", "Texture": "xvp:textures/bedrock/vehicle/kf51.png"}]})
atlas = Image.open(io.BytesIO(base64.b64decode(source["textures"][0]["source"].split(",", 1)[1]))).convert("RGBA")
for index, color in enumerate(("#102134", "#28282c", "#484644")):
    atlas.paste(color, (32 * index, 472, 32 * index + 32, 504))
for tone in range(-8, 3):
    start = 208 + 16 * (tone + 8)
    color = tuple(round(channel * (1 + tone * .04)) for channel in (212, 185, 139))
    atlas.paste(color, (start, 448, start + 16, 464))
atlas.save(ASSETS / "textures/bedrock/vehicle/kf51.png")
