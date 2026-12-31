# SPDX-License-Identifier: GPL-3.0-only
"""Convert the M1E3 MetLife V4 source to SBW models, track paths and pose curves."""
import base64
from collections import defaultdict
from io import BytesIO
import json
from math import cos, pi, sin
from pathlib import Path
import re

from PIL import Image
from bedrock_parts import cube, mesh, pivot, save
from optimize_public import cull
from vehicle_lods import BELTS, Parts, chassis, triangles

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
SOURCE = json.loads((ROOT / "art/m1e3/M1E3_MetLife_v4_LOD0.bbmodel").read_bytes())
ELEMENTS = {part["uuid"]: part for part in SOURCE["elements"]}
GROUPS = {group["uuid"]: group for group in SOURCE["groups"]}
ORIGINS = {group["name"]: group["origin"] for group in GROUPS.values()}
ACTIONS = {"hatches_open": 1.24, "sight_open": .59, "main_fire": 1.06,
           "rws_burst": .192, "ride_height": 1.24, "idle": 7.6}
NAMES = dict(m1e3="root", hull="base", turret_yaw="turret", gun_pitch="barrel",
             rws_yaw="passengerWeaponStationYaw", rws_pitch="passengerWeaponStationPitch")
for clip in SOURCE["animations"]:
    if clip["name"] in ACTIONS:
        for animation in clip["animators"].values():
            key = animation["name"]
            NAMES.setdefault(key, "move_" + key)
for side in "lr":
    for index in range(7):
        NAMES[f"road_{side}_{index + 1}"] = f"wheel{side.upper()}{index}"
    NAMES["idler_" + side] = "wheel" + side.upper() + "7"
    NAMES["drive_" + side] = "wheel" + side.upper() + "8"

BELTS["m1e3"] = [(19.744, -32.92), (17.77, -52.28), (13.98, -56.68), (8.9, -54.33),
                 (.784, -34.1), (.784, 35.5), (8.13, 52.76), (12.9, 56.5),
                 (18.42, 54.39), (19.744, 48.42)]


def track_path():
    """Retain the actual shoe centres at each bend. SBW resamples the loop to 40 links."""
    samples = [60, 35, *range(34, 22, -1), 2, 1, *range(75, 59, -1)]
    top, front = ORIGINS["shoe_l_60"][1:]
    positions = []
    for index in samples:
        _, height, depth = ORIGINS[f"shoe_l_{index:02}"]
        positions.append([round(height - top, 5), round(depth - front, 5)])
    assert positions[0] == positions[-1] == [0, 0]
    return positions


def belt_links(bones, node, side):
    reference = next(item for item in node["children"] if GROUPS[item["uuid"]]["name"].endswith("_01"))
    lateral = GROUPS[reference["uuid"]]["origin"][0]
    top, front = ORIGINS["shoe_l_60"][1:]
    plate, pad = (cube(ELEMENTS[part]) for part in reference["children"][:2])
    plate["origin"][1:] = [round(top - .5, 6), round(front - 3, 6)]
    plate["size"][1:] = [1.0, 6]
    pad["origin"] = [round(-lateral - 4.18, 6), round(top + .47, 6), round(front - 2.23, 6)]
    pad["size"] = [8.36, .32, 4.46]
    for index in range(40):
        bones.append(dict(name=f"trackMov{side}{index}", parent="root",
                          pivot=[-lateral, top, front], cubes=[plate, pad]))


def detail(group, part, level):
    label = re.sub(r"_\d+$", "", part["name"])
    if level and group.startswith("seat_"):
        return label in ("seat_shell", "head_pad", "thigh_pad", "back_pad") or (
            level == 1 and label in ("arm_cap", "shoulder_wing", "shoulder_web", "knee_roll", "side_roll"))
    if level and group.endswith(("_console", "_controls")):
        return label in ("instrument_unit", "display", "soft_bezel") or level == 1
    if level >= 2 and group in ("side_trim_r", "side_trim_l", "aft_liner", "roof_trim", "panel_surround"):
        return False
    if level and group == "crew_liner":
        return level <= 2
    if group.startswith(("road_", "idler_", "drive_")):
        if level >= 2:
            return False
        if part["type"] == "mesh":
            return not level or not label.startswith("inner_")
        return label == "drive_tooth" and not level
    if not level:
        return True
    if group.startswith("arm_") or label in ("fastener", "screw", "bolt", "rivet", "hub_bolt", "wing_nut", "pin"):
        return False
    if level == 1:
        return label not in ("sleeve_clamp", "lift_eye")
    if level == 2 and (group.startswith(("hatch_lift", "hatch_rail", "spare_links_", "tow_"))
                       or label in ("rail_web", "cooling_louver", "inlet_foil", "rear_view", "rear_lens",
                                    "case_band", "engine_hinge", "bumper", "lamp_guard", "coupler")):
        return True
    if level == 3 and label in ("inlet_foil", "cooling_louver"):
        return part["name"].endswith(("2", "4", "6", "8", "0"))
    if level == 3 and (label in ("coax_mouth", "cap", "shoe") or group.startswith(("hatch_rail", "hatch_lift"))):
        return True
    if level == 3 and group == "bustle":
        return label in ("neck", "cassette", "cassette_base", "rear_door", "crown", "tapered_flank",
                         "outer_box", "angled_corner", "top_frame", "top_panel", "upper_lip", "rail_sill",
                         "rear_panel", "rear_insert", "case")
    if level == 4:
        if group.startswith("turret_side_"):
            return label in ("saddle_bin", "overhanging_cover")
        if group == "engine_bay":
            return label in ("engine_lower", "engine_upper", "engine_slope", "deck_cheek", "rear_cover", "top_grille")
        if group == "bustle":
            return label in ("neck", "cassette", "cassette_base", "rear_door", "crown", "tapered_flank",
                             "outer_box", "angled_corner", "top_frame")
        if group == "stern":
            return label in ("transom", "rear_armor", "wing_floor", "deflector", "outer_flap", "louver_bed")
        if group == "gun_pitch":
            return label in ("upper_jaw", "lower_jaw", "raked_shield", "mantlet_collar")
        if group == "turret_shell":
            return label not in ("raceway", "collar", "raceway_strap", "roof_liner", "bridge")
        if group == "observation":
            return label in ("visor_body", "glassbed", "met_base", "mast", "pod_foot")
        if group.startswith("sponson_"):
            return label in ("overtrack", "mudguard", "fold", "shoulder_box", "outboard_case")
    if group.startswith(("spare_links_", "suspension_", "hatch_rail", "hatch_lift", "tow_", "cheek_sensor")):
        return False
    if group in ("reserve_r", "reserve_l"):
        return label == "spare" and level == 2
    if group.startswith("skirt_"):
        return label in ("lead_plate", "ballistic_panel", "rear_step", "rear_flap", "sprocket_cutout", "leading_cap")
    if group.startswith("sponson_"):
        return label in ("overtrack", "mudguard", "fold", "return", "flap", "bin_ramp", "cheek_return",
                         "shoulder_box", "lid", "outboard_case", "case_lid", "wing_return")
    if group == "bustle":
        return label in ("neck", "cassette", "cassette_base", "rear_door", "crown", "tapered_flank",
                         "outer_box", "box_lower", "angled_corner", "top_frame", "top_panel", "upper_lip",
                         "rail_sill", "rail_cap", "rail_rise", "rear_panel", "rear_insert", "case", "tool")
    if group == "engine_bay":
        return label in ("engine_lower", "engine_upper", "engine_slope", "deck_cheek", "inlet",
                         "rear_cover", "cover_lip", "top_grille", "stiffener", "spine") or (
                             level == 2 and label == "fin" and part["name"].endswith(("2", "4", "6", "8", "0")))
    if group == "stern" and level == 3:
        return label in ("transom", "cap", "rear_armor", "undersill", "wing_floor", "deflector", "outer_flap",
                         "lamp_guard", "tail_body", "rear_lamp", "louver_bed", "top", "stile")
    if group == "stern":
        return label in ("transom", "cap", "rear_armor", "undersill", "wing_floor", "deflector", "outer_flap",
                         "tail_body", "rear_lamp", "louver_bed", "rear_deflector", "towing_block", "top", "stile")
    if group == "gun_recoil":
        return label in ("inner_tube", "thermal_sleeve", "evacuator", "forward_sleeve", "muzzle",
                         "bore_shadow", "mrs_pedestal", "mrs_hood", "mrs_window")
    if group == "canister":
        return level == 2 and label in ("base", "can", "cap")
    if level == 2:
        return True
    if group in ("optic_yaw", "optic_pitch", "mast_head", "observation"):
        return label in ("visor_body", "glassbed", "prism", "met_base", "mast", "module", "eye_plate",
                         "retaining_ring", "ir_lens", "wide_lens", "pod_foot", "cap", "sleeve", "whip", "socket",
                         "cover", "fork", "yoke_floor")
    if group.startswith("turret_side_"):
        return label in ("saddle_bin", "overhanging_cover", "rail", "side_camera")
    if group.startswith("lamp_bank_"):
        return level == 3
    if group == "rws_yaw":
        return label in ("station_pedestal", "cradle", "fork", "box", "box_mount", "support", "optic_pod",
                         "optic_face") or level == 3 and label in ("optic_seal", "lens")
    if group == "rws_pitch":
        return label in ("cross_pin", "rocker", "receiver", "receiver_top", "cowl", "servo",
                         "canister", "buffer", "cap_rear", "cap_front",
                         "saddle", "rack_rail", "support_beam", "outrigger")
    if group == "rws_slide":
        return label in ("barrel", "muzzle")
    if group == "gun_pitch":
        return label in ("trunnion", "upper_jaw", "lower_jaw", "raked_shield", "mantlet_collar", "coax_sleeve")
    if group == "crew_cell":
        return label in ("fixed_edge", "central_bridge", "liner", "rear_lintel", "front_bulkhead", "inclined_rim")
    if group.startswith("hatch_"):
        return label == "cover"
    if group == "tub":
        return label in ("belly", "side_wall", "front_core", "sill", "upper", "afterdeck", "race_floor",
                         "deck_side", "forward_deck", "back_deck", "deck_step")
    if group == "bow":
        return label in ("chin", "subfloor", "beak_sill", "lamp_carrier", "glacis", "deep_light", "corner_block")
    return group in ("turret_shell", "sight_shutter") or group == "bow_cameras" and level == 3


def launcher(part):
    """Leave the front of the tube open behind the removable olive cover."""
    front = min(p[2] for p in part["vertices"].values())
    faces = {}
    for name, face in part["faces"].items():
        if all(part["vertices"][k][2] == front for k in face["vertices"]):
            if part["name"] != "cap_front":
                continue
            face = dict(face, uv={k: [408, 348] for k in face["vertices"]})
        faces[name] = face
    return dict(part, faces=faces)


def walk(bones, node, level, parent=None):
    group = GROUPS[node["uuid"]]
    key = group["name"]
    if key in ("track_l", "track_r"):
        belt_links(bones, node, key[-1].upper())
        return
    name = NAMES.get(key, key)
    bone = dict(name=name, pivot=pivot(group["origin"]))
    if parent:
        bone["parent"] = parent
    if key != "gun_pitch" and any(group.get("rotation", [])):
        pitch, yaw, roll = group["rotation"]
        bone["rotation"] = [-pitch, -yaw, roll]
    bones.append(bone)
    for child in node["children"]:
        if isinstance(child, dict):
            walk(bones, child, level, name)
            continue
        part = ELEMENTS[child]
        if not detail(key, part, level):
            continue
        destination = bone
        if key == "rws_pitch" and part["name"] in ("canister", "buffer", "cap_front"):
            part = launcher(part)
            if part["name"] == "cap_front":
                destination = dict(name="move_round0", parent=name, pivot=pivot(part["origin"]))
                bones.append(destination)
        if part["type"] == "mesh":
            mesh(destination, part, 512, 512)
        else:
            destination.setdefault("cubes", []).append(cube(part))


def animation():
    tracks = []
    for clip in SOURCE["animations"]:
        action = clip["name"]
        if action not in ACTIONS:
            continue
        duration = ACTIONS[action]
        for source in clip["animators"].values():
            channels = defaultdict(list)
            for key in source["keyframes"]:
                if key["time"] > duration + .00001:
                    continue
                offset = [float(key["data_points"][0][axis]) for axis in "xyz"]
                channels[key["channel"]].append([round(key["time"] / duration, 6), *offset])
            for channel, frames in channels.items():
                assert len(frames) >= 2, (action, source["name"], channel)
                tracks.append(dict(action=action, bone=NAMES[source["name"]], channel=channel,
                                   frames=sorted(frames)))
    return tracks


def octagon(radius):
    # Use the flat-to-centre radius, as in the original wheel and launcher meshes.
    r = radius / cos(pi / 8)
    return [(round(r * cos(a * pi / 8), 6), round(r * sin(a * pi / 8), 6)) for a in range(1, 16, 2)]


def skin(parts, key, a, b, color):
    for i in range(8):
        parts.face(key, [a[i-1], a[i], b[i], b[i-1]], color)


def cap(parts, key, ring, color):
    for i in (1, 3, 5):
        parts.face(key, [ring[0], ring[i], ring[i+1], ring[i+2]], color)


def tube_liner(parts):
    key = "passengerWeaponStationPitch"
    x, y, _ = parts.b["move_round0"]["pivot"]
    def ring(radius, z):
        return [[x + u, y + v, z] for u, v in octagon(radius)]
    bumper = ring(1.776, -15.344)
    lip = ring(1.14, -15.40)
    bore = ring(1.14, -14.50)
    skin(parts, key, lip, bumper, [88, 364])
    skin(parts, key, bore, lip, [104, 364])
    cap(parts, key, bore[::-1], [200, 364])


def static_wheel(parts, key, radius, level):
    x, y, z = parts.b[key]["pivot"]
    side = 1 if x > 0 else -1
    def ring(axial, r):
        return [[x + side * axial, y + u, z + side * v] for u, v in octagon(r)]
    rear, face = ring(-3.4, radius), ring(3.8, radius)
    skin(parts, key, rear, face, [488, 348])
    cap(parts, key, rear[::-1], [8, 348])
    if level < 4:
        rim = ring(3.8, radius * .77)
        skin(parts, key, face, rim, [488, 348])
        face = rim
    if level == 2:
        hub = ring(3.96, radius * .39)
        skin(parts, key, face, hub, [104, 348])
        face = hub
    cap(parts, key, face, [168, 364] if level == 2 else [152, 348])


def running_gear(parts, level):
    # Even the far models keep the gaps between the wheels. All faces merge into root.
    if level >= 2:
        for side in "LR":
            for index in range(9):
                key = f"wheel{side}{index}"
                radius = 5.09 if index < 7 else 4.7 if index == 7 else 5.15
                static_wheel(parts, key, radius, level)
    chassis(parts, "m1e3", min(level, 2))


def export():
    assert SOURCE["resolution"] == {"width": 512, "height": 512}
    texture = "textures/bedrock/vehicle/m1e3.png"
    bitmap = base64.b64decode(SOURCE["textures"][0]["source"].split(",")[1])
    (ASSETS / texture).write_bytes(bitmap)
    alpha = Image.open(BytesIO(bitmap)).convert("RGBA").getchannel("A")
    save(ASSETS / "poses/m1e3.json", animation())
    save(ASSETS / "poses/m1e3_track.json", track_path())
    models = []
    for level, distance in enumerate((0, 16, 24, 32, 64)):
        bones = []
        walk(bones, SOURCE["outliner"][0], level)
        for bone in bones:
            if not bone["name"].startswith("trackMov"):
                cull(bone, alpha)
        description = dict(identifier="geometry.m1e3", texture_width=512, texture_height=512,
                           visible_bounds_width=12, visible_bounds_height=6, visible_bounds_offset=[0, 1.5, 0])
        geometry = dict(description=description, bones=bones)
        parts = Parts(geometry)
        tube_liner(parts)
        path = "models/bedrock/vehicle/m1e3.geo.json"
        if level:
            running_gear(parts, level)
            geometry["bones"] = list(parts.b.values())
            path = f"models/bedrock/vehicle_lod/m1e3.lod{level}.geo.json"
        save(ASSETS / path, {"format_version": "1.12.0", "minecraft:geometry": [geometry]})
        models.append(dict(Model="xvp:" + path, Texture="xvp:" + texture))
        if level:
            models[-1]["LODDistance"] = distance
        print(level, triangles(geometry["bones"]), len(geometry["bones"]))
    save(ASSETS / "sbw/vehicles/m1e3.json", dict(Models=models))


if __name__ == "__main__":
    export()
