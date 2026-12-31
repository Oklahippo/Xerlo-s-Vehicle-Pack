"""Build F-35B and LY-1 geometry, keyframes and distance models from the original art."""
import base64
from collections import defaultdict
from io import BytesIO
import json
from math import cos, sin, tau
from pathlib import Path

import numpy as np
from PIL import Image

from bedrock_parts import cube, mesh, pivot, save
from f35_airframe import (airframe, blend_shoulders, gun_pod, hatch_details,
                          hinge, hinge_frames, nose_gear, prepare_jet)
from hawk_stores import sidewinder
from ly1_cabin import REMOVED, cab_glass, equipment_bays, instruments, prepare_truck, side_window
from shade_vehicle_surfaces import free_strip
from vehicle_lods import Parts, triangles

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
CLIPS = {"ly_1.access": 1.25, "canopy_open": 1.6, "probe_out": 1.8, "gear_down": 2.6,
         "bays_open": 1.4, "vtol_enter": 3.6}
GLASS = {"bubble_R": "canopy", "bubble_L": "canopy", "windshield": "cab", "sideglass": "door"}
WHEELS = {"roll_" + str(index) + side: "wheel" + side + str(index)
          for index in range(1, 5) for side in "LR"}


def animation(source):
    tracks = []
    for clip in source["animations"]:
        action = clip["name"]
        if action not in CLIPS:
            continue
        for animator in clip["animators"].values():
            if animator["name"] in REMOVED:
                continue
            channels = defaultdict(list)
            for key in animator["keyframes"]:
                if key["time"] > CLIPS[action] + 1e-6:
                    continue
                values = [float(key["data_points"][0][axis]) for axis in "xyz"]
                if action == "ly_1.access" and animator["name"] in ("door_L", "door_R"):
                    values[1] = -values[1]
                if action == "bays_open" and animator["name"].startswith("bay_inner_"):
                    # Stop clear of the centreline fairing at full travel.
                    values[2] *= 88 / 98
                channels[key["channel"]].append([round(key["time"] / CLIPS[action], 6), *values])
            for channel, frames in channels.items():
                assert len(frames) >= 2
                frames = sorted(frames)
                if channel == "rotation":
                    frames = hinge_frames(animator["name"], frames)
                tracks.append(dict(action=action, bone="move_" + animator["name"], channel=channel,
                                   frames=frames))
    return tracks


def jet_detail(group, name, level):
    if name.startswith(("canopy_lining", "mark_fan_alert")):
        return False
    if not level:
        return True
    if group == "cockpit":
        if level == 1:
            return name.startswith(("seat_", "head", "backrest", "instrument_case", "glare", "panoramic",
                                    "console", "tub_", "floor", "rear_pressure_wall"))
        return name in ("seat_bucket", "headbox_top", "seat_pan", "glare_shield", "rear_pressure_wall")
    if group in ("nose_wheel", "wheel_L", "wheel_R"):
        return name == "rubber_sidewall" or level == 1 and name == "wheel_rim"
    if group.startswith(("nose_strut", "main_strut")):
        return name in ("upper_oleo", "shaft", "fork", "drag_brace", "main_shock", "oleo", "axle_post", "cross_shaft")
    if name.startswith(("compressor_grate", "oleo_ring", "heat_shield", "strut_socket", "hinge_pin")):
        return False
    if level == 1:
        return True
    if group == "canopy":
        return name.startswith(("bubble", "canopy_rear", "rail", "bow_post", "rear_bow"))
    if group.startswith(("probe_", "actuator", "piston", "roll_post", "weapons_well")):
        return group in ("probe_hatch", "roll_post_R", "roll_post_L") and level == 2
    if group == "lift_system":
        return name in ("fan_floor", "fan_exhaust", "outlet_wall", "outlet_wall_02") or (
            level == 2 and name.startswith("intake_liner"))
    if group == "lift_rotor":
        return name.startswith("blade") or name == "hub"
    if group == "swivel_2":
        return name in ("exhaust", "serrated_feathers", "serrated_feathers_02")
    if group == "boat_tail":
        return name.startswith(("turtledeck", "exhaust_", "outer_fairing", "outrigger", "fairing",
                                "cowling_lip", "fin_pad", "duct_side", "duct_ceiling", "duct_vault"))
    if group == "center_section":
        return name.startswith(("DSI", "shoulder", "inlet", "wing_box", "spine", "keel", "chine_join",
                                "bay_ceiling", "wheel_house", "closing_frame", "central_box", "intake_",
                                "aux_cheek", "sponson_blend", "wheel_apron", "well_side", "well_out"))
    if group == "forebody":
        return name.startswith(("radome", "brow", "cheek", "jaw", "nose_tip", "deck", "nose_bulkhead",
                                "collar", "flank", "lower_cheek", "mark_", "rear_deck", "flush_rim",
                                "probe_recess", "aft_bulkhead", "duct_front", "duct_back", "duct_cheek"))
    if group.startswith("engine_door"):
        return name in ("nozzle_shroud", "nozzle_shoulder")
    if group == "lift_door":
        return name.startswith("lift_cover")
    return True


def truck_detail(group, name, level):
    if group == "locker_bank" or name in ("pivot_mount", "log_book", "pencil"):
        return False
    if name.startswith("mirror"):
        return level < 4 and (level < 2 or name != "mirror_glass")
    if level == 1 and group in ("seat_01", "seat_02"):
        return name in ("seatback", "seat_pad", "fixed_foot", "pedestal")
    if level == 1 and name in ("lift_eye", "handle_foot", "pedal_arm", "hinge_mount", "door_hinge",
                               "rail_leg", "map_clasp", "barrel_rib", "lamp_bezel", "inside_handle"):
        return False
    if level == 1 and name in ("frame_mount", "differential", "door_stop", "rail_boss", "fixed_leaf",
                               "pin", "sleeve", "guard", "map_lamp", "mat", "covered_bin", "gear_grip"):
        return False
    if not level:
        return True
    if group in ("seat_01", "seat_02", "locker_bank", "driveline"):
        return False
    if group in ("driver_seat", "passenger_seat"):
        return name in ("seat_pad", "seat_box", "backrest", "headrest")
    if group == "dash":
        return level == 1 or name in ("dashboard", "console")
    if group == "roof_and_ladder":
        return name != "lift_eye" and (level == 1 or name in ("ladder", "rail", "roof_hatch", "vent"))
    if level == 1:
        return True
    if group == "frame":
        return name in ("frame", "bridge", "inner_arch", "arch_slope", "arch_lip")
    if group == "cab":
        if level == 4:
            return name in ("backwall", "lower_nose", "front_bulkhead", "visor", "center_post", "header",
                            "pillar", "windshield", "cab_side", "headlamp_well", "bumper")
        return name in ("backwall", "lower_nose", "heel", "front_bulkhead", "visor", "roof", "center_post",
                        "header", "pillar", "windshield", "cab_side", "mirror", "mirror_arm", "step",
                        "headlight", "headlamp_well", "bumper", "lower_intake", "skid", "fog", "marker")
    if group == "room_roof":
        return name == "roof_sandwich"
    if group in ("column", "steering_wheel", "cockpit", "step_well", "hatch_latch"):
        return False
    if group.startswith("service_"):
        return name in ("mesh_grille", "service_panel", "perforated_panel", "star_decal", "star_panel", "tail_light")
    if group.startswith("door_"):
        return name in ("door_shell", "sideglass") or (level < 3 and name == "glazing_seal") or (level < 4 and name == "handle")
    if level >= 3 and group == "entry_wall":
        return name in ("rear_jamb", "forward_jamb", "lintel", "threshold", "access_grip")
    if level >= 3 and group == "crew_hatch":
        return name in ("door_panel", "pull_bar")
    if group == "azimuth":
        return name in ("base", "cradle", "side_plate", "journal", "drive_case", "ly_decal", "plate_crown")
    if group == "elevation":
        return name in ("rear_shell", "back_curve", "top_bridge", "optics_barrel", "bezel",
                        "coated_glass", "sensor_box", "sensor")
    return True


def convert(source, level, jet):
    elements = {part["uuid"]: part for part in source["elements"]}
    groups = {group["uuid"]: group for group in source.get("groups", [])}
    mobile = {track["name"] for clip in source["animations"] for track in clip["animators"].values()}
    bones = [dict(name="root", pivot=[0, 0, 0])]
    detail = jet_detail if jet else truck_detail

    def visit(node, parent):
        group = groups.get(node["uuid"], node)
        key = group["name"]
        if not jet and key in REMOVED:
            return
        rotation = group.get("rotation", [0, 0, 0])
        name = "move_" + key if key in mobile or any(rotation) else key
        name = {"airframe": "base", "azimuth": "turret", "elevation": "barrel", **WHEELS}.get(key, name)
        bone = dict(name=name, parent=parent, pivot=pivot(group["origin"]))
        line = hinge(key)
        if line is not None:
            bone["pivot"] = pivot(line.mean(axis=0).round(6).tolist())
        if any(rotation):
            bone["rotation"] = [-rotation[0], -rotation[1], rotation[2]]
        bones.append(bone)
        glass = None
        for child in node["children"]:
            if isinstance(child, dict):
                visit(child, name)
                continue
            part = elements[child]
            if not detail(key, part["name"], level):
                continue
            target = bone
            if part["name"] in GLASS:
                if glass is None:
                    glass = dict(name="move_pane_" + key, pivot=bone["pivot"], parent=name)
                    bones.append(glass)
                target = glass
            if part["type"] == "mesh":
                if not jet and part["name"] == "sensor":
                    for face in part["faces"].values():
                        for point in face["uv"].values():
                            if 146 <= point[0] <= 150 and 2 <= point[1] <= 6:
                                point[0] += 72
                if part["name"] == "sideglass":
                    part = side_window(part)
                first = len(target.get("poly_mesh", {}).get("polys", []))
                mesh(target, part, 1024, 1024)
                if jet:
                    blend_shoulders(target["poly_mesh"], part, first)
            else:
                target.setdefault("cubes", []).append(cube(part))

    for root in source["outliner"]:
        visit(root, "root")
    if not jet:
        bones.append(dict(name="laser", parent="barrel", pivot=[0, 63.2, -43.2]))
    return bones


class Palette:
    def __init__(self, geo, image, glazing=False):
        self.image = image
        self.rows = 1 if glazing else 2
        self.start = np.array(free_strip(geo, 1024, 1024, 256, 44 if glazing else 48))
        self.tiles = {}

    def __call__(self, color):
        if isinstance(color, str):
            color = tuple(bytes.fromhex(color)) + (255,)
        if color not in self.tiles:
            row, column = divmod(len(self.tiles), 32)
            assert row < self.rows
            tile = self.start + [8 * column, 8 * row]
            self.image.paste(color, (*tile, *(tile + 8)))
            self.tiles[color] = tile + 2
        return self.tiles[color]


def block(bone, center, size, tile, angle=0):
    center = np.array(center, dtype=float)
    faces = {side: dict(uv=tile.tolist(), uv_size=[4, 4])
             for side in ("north", "south", "west", "east", "up", "down")}
    part = dict(origin=(center - np.array(size) / 2).round(5).tolist(), size=size, uv=faces)
    if angle:
        part.update(pivot=center.tolist(), rotation=[0, 0, angle])
    bone.setdefault("cubes", []).append(part)


def equip(parts, color, level):
    def add(name, origin):
        bone = dict(name=name, pivot=origin, parent="base")
        parts.b[name] = bone
        return bone

    def store(name, center, profile, paint, fins):
        lateral, height, depth = center
        bone = add(name, center)
        if level >= 3:
            block(bone, center, [profile[1][1] * 2] * 2 + [profile[-1][0] - profile[0][0]], color(paint))
            return
        count = 8 if level == 0 else 6
        rings = [[[round(lateral + radius * cos(tau * index / count), 4),
                   round(height + radius * sin(tau * index / count), 4), depth + offset]
                  for index in range(count)] for offset, radius in profile]
        parts.loft(name, rings, color(paint), color("36424c").tolist())
        for offset, span, chord in fins:
            for angle in (45, -45):
                block(bone, [lateral, height, depth + offset], [.26, span, chord], color("596468"), angle)
        if level == 0:
            for offset, stripe in ((profile[1][0] + 1, "d1a445"), (profile[-2][0] - 1, "64463c")):
                diameter = 2 * profile[1][1] - .06
                block(bone, [lateral, height, depth + offset], [diameter, diameter, .78], color(stripe), 45)
        if name.startswith("move_bomb") and level < 2:
            block(bone, [lateral, height, depth - 17.5], [1.6, 1.6, 2.4], color("384344"))

    pod = add("gun_pod", [0, 18, 18])
    gun_pod(parts, color, level, block)
    for index, sign in enumerate((1, -1)):
        for station, (lateral, depth, height) in enumerate(((51.5, 33, 29), (66, 39, 29.5), (81, 44, 34))):
            lateral *= sign
            rack = add(f"pylon_{index}_{station}", [lateral, 37, depth])
            rail = station == 2
            bottom = height + (1 if rail else 2)
            if level < 3:
                parts.body(rack["name"], [(depth - 14, lateral, .65, bottom + 2, bottom + 3),
                                          (depth - 3, lateral, 1.45, bottom, 40.6),
                                          (depth + 6, lateral, 1.45, bottom, 40.6),
                                          (depth + 11, lateral, .8, bottom + .6, 37.8)], color("727e8e"))
                block(rack, [lateral, bottom + .6, depth], [2.85, 1.25, 30 if rail else 22], color("404c5c"))
                if not rail and level == 0:
                    for offset in (-6, 6):
                        block(rack, [lateral, bottom, depth + offset], [4.24, 1.32, 1.25], color("45505c"))
            else:
                block(rack, [lateral, (bottom + 40.6) / 2, depth], [2.7, 40.6 - bottom, 19], color("727e8e"))
            if rail:
                missile = add("move_air" + str(index), [lateral, height, depth])
                missile["cubes"] = []
                if level < 2:
                    sidewinder(missile, color)
                else:
                    block(missile, missile["pivot"], [2, 2, 47], color("b9c3c9"))
                    block(missile, [lateral, height, depth + 19], [.35, 5, 4], color("96a3ab"), 45)
        for pair, (lateral, height, depth) in enumerate(((16.96, 30.95, 5), (51.5, 29, 33))):
            store("move_bomb" + str(pair * 2 + index), [sign * lateral, height, depth],
                  [(-16.5, .7), (-10, 2.27), (9, 2.27), (16.5, 1.35)], "656955",
                  [(12.9, 7.6, 6.4)])
        rack = parts.b[f"pylon_{index}_1"]
        for depth in (33.5, 44.5) if level < 3 else (39,):
            block(rack, [sign * 66, 30.95, depth], [8, 1.15, 1.4], color("45505c"))
        for pair, lateral in enumerate((63, 69)):
            name = "move_sdb" + str(pair * 2 + index)
            store(name, [sign * lateral, 28.875, 39],
                  [(-14, .45), (-10.8, 1.31), (9.3, 1.31), (13, .94)], "aeb9c3",
                  [(10.3, 5.2, 4)])
            if level < 3:
                block(parts.b[name], [sign * lateral, 29.96, 39], [1.55, .62, 16.4], color("687380"))
            if level < 2:
                block(parts.b[name], [sign * lateral, 28.875, 24.94], [.85, .85, .58], color("36424c"))
        store("move_radar" + str(index), [sign * 9.44, 31.62, 5],
              [(-28, .32), (-21, 1.43), (24, 1.43), (27, 1.2)], "aeb9c3",
              [(6, 7.25, 5), (23, 6.7, 4)])
        if level < 3:
            block(pod, [sign * 9.44, 33.25, 5], [1.9, .65, 24], color("45505c"))
            block(pod, [sign * 16.96, 33.3, 5], [2.35, .8, 20], color("45505c"))



def distant(parts, color, level, jet):
    if jet:
        parts.omit("move_probe_* move_piston* move_actuator* move_vane_0* move_lift_rotor optics")
        parts.omit("move_swivel_1 move_swivel_2")
        for key, start, end in (("move_swivel_1", 61.76, 72.96), ("move_swivel_2", 72.96, 91)):
            parts.body(key, [(start, 0, 10, 29, 49), (end, 0, 9.4, 30, 48.6)],
                       color("50555a"), color("222933").tolist())
        for key in ("move_wheel_L", "move_wheel_R", "move_nose_wheel"):
            parts.omit(key)
            lateral, height, depth = parts.b[key]["pivot"]
            parts.tyre(key, lateral, height, depth, 3.9, height if lateral == 0 else 6.14, color("21242a"))
        if level == 4:
            parts.omit("forebody center_section boat_tail lift_system move_nose_door_* move_bay_*")
            parts.omit("move_vane_door_* move_aux_inlet_* move_main_door_* move_engine_door_*")
            parts.body("base", [(-124.8, 0, .4, 36, 37), (-94, 0, 9, 28, 47), (-63, 0, 15, 26, 52),
                                (-28, 0, 25, 25, 54), (9, 0, 38, 25, 54), (52, 0, 36, 28, 50),
                                (75, 0, 29, 34, 43), (86, 0, 18, 37, 42)], color("687380"))
            for key in ("move_nose_strut", "move_main_strut_R", "move_main_strut_L"):
                parts.omit(key)
                lateral, height, depth = parts.b[key]["pivot"]
                block(parts.b[key], [lateral, height - 14.8, depth], [2.5, 30, 2.5], color("aeb9c3"))
    else:
        parts.omit("driveline steer_* move_steer_* belly_cover roof_and_ladder frame")
        block(parts.b["frame"], [0, 16, 0], [32, 10, 196], color("26372f"))
        for key in WHEELS.values():
            parts.omit(key)
            lateral, height, depth = parts.b[key]["pivot"]
            parts.tyre(key, lateral, height, depth, 9, 10.4, color("202328"))
        parts.omit("move_steering_wheel move_column")
        if level == 4:
            parts.omit("turret barrel")
            block(parts.b["turret"], [0, 57, -27.4], [28, 8, 24], color("c5c8ca"))
            block(parts.b["barrel"], [0, 64, -26], [18, 19, 29], color("e1e4e5"))
            block(parts.b["barrel"], [0, 63.2, -42], [12, 12, 3], color("163859"))
            block(parts.b["barrel"], [0, 75, -34], [15, 4, 18], color("d2d5d6"))


def export(key, source_name):
    source = json.loads((ROOT / "art" / key / source_name).read_bytes())
    assert source["resolution"] == {"width": 1024, "height": 1024}
    jet = key == "f_35b"
    if jet:
        original = prepare_jet(source)
    else:
        prepare_truck(source)
    texture = f"textures/bedrock/vehicle/{key}.png"
    image = Image.open(BytesIO(base64.b64decode(source["textures"][0]["source"].split(",")[-1]))).convert("RGBA")
    if not jet:
        instruments(image, ASSETS / "textures/bedrock/vehicle/zbd_100.png")
    save(ASSETS / f"poses/{key}.json", animation(source))
    entries = []
    for level, distance in enumerate((0, 16, 24, 32, 64)):
        description = dict(identifier="geometry." + key, texture_width=1024, texture_height=1024,
                           visible_bounds_width=19, visible_bounds_height=8, visible_bounds_offset=[0, 2.5, 0])
        geo = dict(description=description, bones=convert(source, level, jet))
        if not level:
            color = Palette(geo, image, glazing=not jet)
        parts = Parts(geo)
        if jet:
            airframe(parts, color, level, original)
            nose_gear(parts, color, level, block)
            hatch_details(parts, color, level, block)
            equip(parts, color, level)
        else:
            cab_glass(parts, color)
            equipment_bays(parts, color, level, block)
        if level >= 3:
            distant(parts, color, level, jet)
        geo["bones"] = list(parts.b.values())
        path = f"models/bedrock/vehicle/{key}.geo.json"
        if level:
            path = f"models/bedrock/vehicle_lod/{key}.lod{level}.geo.json"
        save(ASSETS / path, {"format_version": "1.12.0", "minecraft:geometry": [geo]})
        entries.append(dict(Model="xvp:" + path, Texture="xvp:" + texture))
        if level:
            entries[-1]["LODDistance"] = distance
        print(key, level, triangles(geo["bones"]), len(geo["bones"]))
    image.save(ASSETS / texture)
    save(ASSETS / f"sbw/vehicles/{key}.json", dict(Models=entries))


if __name__ == "__main__":
    export("f_35b", "F-35B.bbmodel")
    export("ly_1", "LY-1_v7.bbmodel")
