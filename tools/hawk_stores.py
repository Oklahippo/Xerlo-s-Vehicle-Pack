"""Attach the Comanche stores and a new Sidewinder to the Hawk's existing stations."""
from copy import deepcopy
import json

import numpy as np
from PIL import Image

from shade_vehicle_surfaces import free_strip


def reshape(source):
    elements = {item["uuid"]: item for item in source["elements"]}
    groups = {group["uuid"]: group for group in source["groups"]}
    stations = {
        (120.851, 18.723): (115.745, 22.979, 1.702),
        (120.851, 17.629): (115.745, 22.249, 2.553),
        (120.851, 15.532): (115.745, 18.723, 2.553),
        (117.872, 21.277): (112.766, 25.532, 4.255),
        (117.872, 18.869): (112.766, 23.343, 6.809),
        (117.872, 15.532): (112.766, 18.723, 6.809),
        (108.511, 15.532): (108.511, 18.723, 10.638),
        (108.511, 14.266): (108.511, 17.8, 10.638),
    }

    def move(item, offset):
        for field in ("origin", "from", "to"):
            if field in item:
                item[field] = np.add(item[field], offset).tolist()

    def visit(node, offset=(0, 0, 0)):
        group = groups[node["uuid"]]
        name = group["name"]
        sign = 1 if name.endswith("_R") else -1
        if name == "Hawk_turret":
            offset = (0, 3.191, 5.0)
        elif name == "nose_sensor":
            offset = (0, 2.60, -1.89362)
            group["rotation"] = [0, 0, 0]
        elif name.startswith("M299_"):
            offset = (-sign * 7.25, 0, 0)
        elif name.startswith("9X_rail_"):
            offset = (-sign * 11.2, -1.25, 0)
        move(group, offset)
        for child in node["children"]:
            if not isinstance(child, str):
                visit(child, offset)
                continue
            item = elements[child]
            if name == "Hawk_nose" and item["name"].startswith(("sensor_base", "sensor_seal")):
                move(item, (0, 1.9, -2.957))
            elif name in ("Hawk_nose", "cockpit") and item["type"] == "mesh":
                for key, point in item["vertices"].items():
                    lateral, height, depth = np.add(point, item["origin"])
                    station = stations.get((round(-depth, 3), round(height, 3)))
                    if station:
                        forward, up, width = station
                        item["vertices"][key] = np.subtract(
                            [np.copysign(width, lateral), up, -forward], item["origin"]).tolist()
            elif name.startswith("Hawk_stub_"):
                if item["type"] == "mesh":
                    for point in item["vertices"].values():
                        point[0] -= sign * 12.4 * (abs(item["origin"][0] + point[0]) - 19.14893) / 37.02128
                elif not item["name"].startswith("glove"):
                    move(item, (-sign * 12.4, 0, 0))
            else:
                move(item, offset)
                if name.startswith("9X_rail_"):
                    pivot = np.array(group["origin"])
                    for field in ("from", "to", "origin"):
                        lateral, height, depth = item[field] - pivot
                        item[field] = (pivot + [sign * height, -sign * lateral, depth]).tolist()
                    low, high = item["from"], item["to"]
                    item["from"] = list(map(min, low, high))
                    item["to"] = list(map(max, low, high))

    for root in source["outliner"]:
        visit(root)


def equip(bones, image, baseline, assets):
    from bake_vehicle_light import transform
    donor = json.loads((baseline / "models/bedrock/vehicle/rah_66.geo.json").read_bytes())
    parts = {bone["name"]: bone for bone in donor["minecraft:geometry"][0]["bones"]}
    skin = Image.open(baseline / "textures/bedrock/vehicle/rah_66.png").convert("RGBA")
    weapons = json.loads((assets.parents[1] / "data/xvp/sbw/vehicles/comanche_beast.json").read_bytes())["Weapons"]
    for key in ("Rocket", "DriverMissile", "AirMissile"):
        weapons[key]["ShootPos"]["Positions"] = []
        weapons[key]["ShootPos"]["ShootPositionForHud"] = [0, 1.6, 8.8]
    weapons["AirMissile"]["Name"] = "weapon.xvp.aim9x"
    weapons["DriverMissile"]["Magazine"] = 8
    anchors = {bone["name"]: bone for bone in bones}
    start = np.array(free_strip({"bones": bones}, *image.size, 128, 64))
    colors = {}

    def swatch(color):
        if color not in colors:
            index = len(colors)
            assert index < 128 and color[3] == 255, color
            tile = start + np.array([index % 16, index // 16]) * 8
            image.paste(color, (*tile, *(tile + 8)))
            colors[color] = tile + 2
        return colors[color]

    def copy_part(key, parent, center):
        part = deepcopy(parts[key])
        offset = np.subtract(center, part["pivot"])
        part.update(parent=parent, pivot=list(center))
        for box in part.get("cubes", []):
            for field in ("origin", "pivot"):
                if field in box:
                    box[field] = (box[field] + offset).tolist()
            for face in box["uv"].values():
                sample = face["uv"] + np.array(face["uv_size"]) / 2
                face.update(uv=swatch(skin.getpixel(tuple(sample.astype(int)))).tolist(), uv_size=[4, 4])
        mesh = part.get("poly_mesh")
        if mesh:
            mesh["positions"] = (mesh["positions"] + offset).tolist()
            for coord in mesh["uvs"]:
                pixel = (int(coord[0] * skin.width), int((1 - coord[1]) * skin.height))
                horizontal, vertical = (swatch(skin.getpixel(pixel)) + 2) / image.size
                coord[:] = [float(horizontal), float(1 - vertical)]
        bones.append(part)
        return part

    for side_index, side in enumerate("LR"):
        sign = 1 if side == "L" else -1
        parent = "Hawk_stub_" + side
        matrix = transform(anchors[parent])

        def mount(key, prefix, part, index, length):
            positions = weapons[key]["ShootPos"]["Positions"]
            if not positions:
                positions.extend([None] * weapons[key]["Magazine"])
            assert positions[index] is None
            part["name"] = "move_" + prefix + str(index)
            tip = np.subtract(part["pivot"], [0, 0, length])
            position = (matrix @ np.append(tip, 1))[:3]
            positions[index] = np.round(position * [1, 1, -1] / 16, 6).tolist()

        rack = anchors["M299_" + side]["pivot"]
        for slot in range(4):
            center = [rack[0] + sign * (-3.1 if slot % 2 == 0 else 3.1),
                      14.48 if slot < 2 else 9.36, rack[2]]
            missile = copy_part("move_at" + str(side_index), "M299_" + side, center)
            mount("DriverMissile", "at", missile, slot * 2 + side_index, 13.16)

        pod = "M261_" + side
        center = [sign * 42.5, 13.12, -79.15]
        copy_part(pod, parent, center)
        shift = np.subtract(center, parts[pod]["pivot"])
        for index in range(side_index, 38, 2):
            key = "move_rocket" + str(index)
            rocket = copy_part(key, pod, (parts[key]["pivot"] + shift).tolist())
            mount("Rocket", "rocket", rocket, index, 11.952)

        rail = "9X_rail_" + side
        center = [anchors[rail]["pivot"][0] + sign * 4.07, anchors[rail]["pivot"][1], -79.15]
        missile = dict(parent=rail, pivot=center, cubes=[])
        sidewinder(missile, swatch)
        bones.append(missile)
        mount("AirMissile", "air", missile, side_index, 24)
    return weapons


def sidewinder(missile, swatch):
    center = missile["pivot"]

    def box(offset, size, color, roll=0):
        tile = swatch(tuple(bytes.fromhex(color)) + (255,))
        origin = center + np.array(offset) - np.array(size) / 2
        faces = {side: dict(uv=tile.tolist(), uv_size=[4, 4])
                 for side in ("north", "south", "west", "east", "up", "down")}
        part = dict(origin=origin.tolist(), size=size, uv=faces)
        if roll:
            part.update(pivot=center, rotation=[0, 0, roll])
        missile["cubes"].append(part)

    box([0, 0, 1], [1.92, 1.92, 42], "b9c3c9")
    box([0, 0, -21.25], [1.78, 1.78, 2.5], "515c60")
    box([0, 0, -23], [1.48, 1.48, 1], "344347")
    box([0, 0, -23.75], [1, 1, .5], "202e31")
    box([0, 0, -15], [2, 2, .74], "e2bd42")
    box([0, 0, 7], [2, 2, .74], "815138")
    box([0, 0, 22.55], [2, 2, 1.1], "636c70")
    box([0, 0, 23.22], [1.48, 1.48, .24], "293036")
    for angle in (45, -45):
        box([0, 0, -17.7], [.22, 3.46, 1.85], "89969e", angle)
        box([0, 0, 18.65], [.25, 4.4, 5.1], "96a3ab", angle)
        box([0, 0, 19.8], [.25, 5.85, 2.8], "96a3ab", angle)


def configure(vehicle, weapons, bones):
    turret = next(bone for bone in bones if bone["name"] == "turret")
    pivot = np.array(turret["pivot"]) * [1, 1, -1] / 16
    vehicle.update(TurretPos=pivot.round(6).tolist(), BarrelPos=[0, 0, 0], TurretControllerIndex=1,
                   TurretTurnSpeed=[15, 15], TurretPitchRange=[-50, 12], TurretYawRange=[-110, 110],
                   Weapons=weapons, HasDecoy=True)
    cannon = weapons["Cannon"]
    cannon["Name"] = "weapon.xvp.m197_ap"
    cannon["AmmoType"][1]["Override"]["Name"] = "weapon.xvp.m197"
    cannon["ShootPos"]["Positions"] = [[0, 0, 1.5]]
    pilot, gunner = vehicle["Seats"][:2]
    pilot.update(Weapons=["Rocket", "DriverMissile", "AirMissile"], HasThermalImaging=True)
    gunner.update(Weapons=["Cannon", "DriverMissile", "AirMissile"], Sensitivity=[.65, .8, .85],
                  MinPitch=-50, MaxPitch=12, MinYaw=-110, MaxYaw=110, HasThermalImaging=True)
    for seat in (pilot, gunner):
        seat["CameraPos"]["ZoomPosition"] = [0, 1.6, 8.8]
    gunner["CameraPos"]["ZoomDirection"] = "Barrel"
    sensor = next(bone for bone in bones if bone["name"] == "nose_sensor")
    gunner["CameraPos"]["ZoomPosition"] = [0, round(sensor["pivot"][1] / 16, 5),
                                          round((4.3 - sensor["pivot"][2]) / 16, 5)]
    for key in ("DriverMissile", "AirMissile"):
        # Keep the shared weapon definition's heat field last on re-export.
        heat = weapons[key].pop("HeatPerShoot", None)
        weapons[key]["UseNacelleCamera"] = False
        if heat is not None:
            weapons[key]["HeatPerShoot"] = heat
    for sign in (-1, 1):
        vehicle["OBB"].append(dict(Position=[sign * 2.12, 1.27, 5], Size=[.96, .38, .62]))
