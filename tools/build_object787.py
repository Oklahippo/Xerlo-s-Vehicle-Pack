"""Export the supplied Blockbench 5 model with SBW running gear and distance models."""
import base64
import json
from pathlib import Path

from bedrock_parts import cube, mesh, pivot, save
from vehicle_lods import BELTS, Parts, chassis, triangles

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
SOURCE = json.loads((ROOT / "art/object_787/Object_787_v4.bbmodel").read_bytes())
GROUPS = {group["uuid"]: group for group in SOURCE["groups"]}
ELEMENTS = {part["uuid"]: part for part in SOURCE["elements"]}
NAMES = dict(object_787="root", hull="base", turret_yaw="turret", gun_pitch="barrel",
             commander_station="passengerWeaponStationYaw", commander_mg="passengerWeaponStationPitch")
for key in ("recoil_L", "recoil_R", "hatch_L", "hatch_R", "hatch_driver", "assist_rod", "assist_sleeve",
            "driver_interior", "commander_interior", "gunner_interior"):
    NAMES[key] = "move_" + key
for side in "LR":
    for index, label in enumerate(["road_" + str(number) for number in range(1, 7)] + ["idler", "sprocket"]):
        NAMES[label + "_" + side] = f"wheel{side}{index}"
BELTS["object_787"] = [(18.688,-46.85),(16,-51),(12,-51),(7,-47),(.64,-35.28),
                       (.64,32.12),(7,44),(11,48.6),(16,48.6),(18.688,44.26)]


def tracks(bones, node, side):
    first = next(child for child in node["children"] if GROUPS[child["uuid"]]["name"].endswith("_01"))
    center = GROUPS[first["uuid"]]["origin"][0]
    links = []
    for key, length, height, thickness in zip(first["children"][:2], (6, 3.1), (18.688, 19.14), (.9, .32)):
        link = cube(ELEMENTS[key])
        link["origin"][1:] = [height - thickness / 2, -46.85 - length / 2]
        link["size"][1:] = [thickness, length]
        links.append(link)
    for index in range(40):
        bones.append(dict(name=f"trackMov{side}{index}", parent="root", pivot=[-center,18.688,-46.85], cubes=links))


def visible(group, part, level):
    label = part["name"]
    if level >= 2 and label in ("mounting_rail", "pad"):
        return False
    if level >= 1 and (label == "pressed_recess" or group.endswith("_interior")):
        return False
    if level >= 2 and (label in ("hub", "exhaust_collar", "exhaust_well", "return_roller")
                       or label.startswith("hanger_") or group.startswith(("suspension_", "skirt_era_"))):
        return False
    if level >= 3 and (label.startswith(("K1_", "rim_", "smoke_pot", "pot_cap"))
                       or group in ("cheek_supports", "feed_L_short", "feed_R_long", "bustle_fittings", "recovery")
                       or label in ("bearing", "journal", "clasp", "band", "lug", "lock")):
        return False
    if level >= 4:
        if group.startswith("fenders_"):
            return label in ("track_shelf", "sponson", "side_skirt", "rear_skirt", "front_fender", "rear_fender")
        if group.startswith("shield_"):
            return label in ("wing_plate", "trunnion_block", "wing_upper_edge")
        if group.startswith("S8_"):
            return label in ("launcher_front", "cover_top", "back_plate")
        if group.startswith("cradle_"):
            return label in ("breech", "rocket_case", "sleeve_core", "mantlet")
        return group in ("hull_armor", "turret_shell", "rear_stowage", "hatch_driver", "hatch_L", "hatch_R",
                         "recoil_L", "recoil_R", "commander_mg", "mg_mount", "optics", "engine_deck")
    return True


def walk(bones, node, level, parent=None):
    group = GROUPS[node["uuid"]]
    key = group["name"]
    if key in ("track_L", "track_R"):
        tracks(bones, node, key[-1])
        return
    name = NAMES.get(key, key)
    body = dict(name=name, pivot=pivot(group["origin"]))
    if parent:
        body["parent"] = "base" if name == "turret" else parent
    bones.append(body)
    for child in node["children"]:
        if isinstance(child, dict):
            walk(bones, child, level, name)
            continue
        part = ELEMENTS[child]
        dest = body
        if key.startswith("S8_") and part["name"].startswith("nose_"):
            row, column = map(int, part["name"][-2:])
            index = (row - 1) * 4 + (column - 1) * 2 + int(key.endswith("R"))
            dest = dict(name=f"move_rocket{index}", parent=name, pivot=pivot(part["origin"]))
            bones.append(dest)
        if not visible(key, part, min(level, 3) if name.startswith(("wheelL", "wheelR")) else level):
            continue
        if part["type"] == "mesh":
            mesh(dest, part, 2048, 2048)
        else:
            plate = cube(part)
            if key.startswith("fenders_") and part["name"] == "track_shelf":
                # Overlap the front mudguard and bridge the narrow gap to the sloped bow.
                lo, hi = list(plate["origin"]), [a+b for a,b in zip(plate["origin"], plate["size"])]
                left = lo[0] > 0
                if left:
                    lo[0] = 15.91
                else:
                    hi[0] = -15.91
                lo[2] = -41.63
                plate.update(origin=lo, size=[round(b-a, 5) for a,b in zip(lo,hi)])
                # The return flange sits inside the running gear, clear of the moving links.
                dest.setdefault("cubes", []).append(dict(origin=[15.98 if left else -16.88, 14.6, -42.1],
                                                         size=[.9, 5.24, 16.2], uv=plate["uv"]))
            dest.setdefault("cubes", []).append(plate)


def export():
    poses = {}
    for clip in SOURCE["animations"]:
        action = clip["name"]
        if action not in ("hatches", "fire_L", "fire_R", "mg_pitch"):
            continue
        tracks = {track["name"]: track["keyframes"] for track in clip["animators"].values()}
        for key, frames in tracks.items():
            if key == "commander_mg":
                continue
            values = {}
            for index, frame in enumerate(frames):
                if action == "hatches" and frame["time"] > 2.4:
                    continue
                time = frame["time"] * 20
                if action == "mg_pitch":
                    time = float(tracks["commander_mg"][index]["data_points"][0]["x"])
                values[time] = [float(frame["data_points"][0][axis]) for axis in "xyz"]
            poses[NAMES[key]] = dict(action=action, rotate=frames[0]["channel"] == "rotation",
                                     frames=[[time, *values[time]] for time in sorted(values)])
    save(ASSETS / "poses/object_787.json", poses)
    texture = "textures/bedrock/vehicle/object_787.png"
    (ASSETS / texture).write_bytes(base64.b64decode(SOURCE["textures"][0]["source"].split(",")[1]))
    models = []
    for level, distance in enumerate((0, 16, 24, 32, 64)):
        bones = []
        walk(bones, SOURCE["outliner"][0], level)
        description = dict(identifier="geometry.object_787", texture_width=2048, texture_height=2048,
                           visible_bounds_width=10, visible_bounds_height=6, visible_bounds_offset=[0, 1.5, 0])
        geo = dict(description=description, bones=bones)
        path = "models/bedrock/vehicle/object_787.geo.json"
        if level:
            parts = Parts(geo)
            chassis(parts, "object_787", level)
            geo["bones"] = list(parts.b.values())
            path = f"models/bedrock/vehicle_lod/object_787.lod{level}.geo.json"
        save(ASSETS / path, {"format_version":"1.12.0", "minecraft:geometry":[geo]})
        models.append(dict(Model="xvp:" + path, Texture="xvp:" + texture))
        if level:
            models[-1]["LODDistance"] = distance
        print(level, triangles(geo["bones"]))
    save(ASSETS / "sbw/vehicles/object_787.json", dict(Models=models))


if __name__ == "__main__":
    export()
