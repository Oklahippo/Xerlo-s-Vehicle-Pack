"""Export MV-75A from Blockbench and the Forge SBW 0.8.9.2 source archive."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from bake_vehicle_light import BASELINE, bake
from bedrock_parts import cube, mesh, pivot, save
from tiltrotor_glass import Windows

root = Path(__file__).resolve().parents[1] / "src/main/resources"
assets = root / "assets/xvp"
vehicles = root / "data/xvp/sbw/vehicles"
model = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
groups = {group["uuid"]: group for group in model["groups"]}
windows = Windows(model)
items = {item["uuid"]: item for item in model["elements"]}
bones = [dict(name="root", pivot=[0, 0, 0])]
names = {"MV75A": "base", "Chin_yaw": "turret", "Chin_pitch": "barrel",
         "NSM_L": "move_nsm", "Red_Wolf_R1": "move_wolf0", "Red_Wolf_R2": "move_wolf1",
         "Three_barrel_cluster": "move_cluster"}
tracks = []
for animation in model["animations"]:
    action = animation["name"]
    if action not in ("gear_up", "crew_L_open", "crew_R_open", "cabin_L_open", "cabin_R_open"):
        continue
    for animator in animation["animators"].values():
        key = animator["name"]
        for channel in ("rotation", "position"):
            frames = sorted((frame for frame in animator["keyframes"] if frame["channel"] == channel),
                            key=lambda frame: frame["time"])
            if frames:
                tracks.append(dict(bone=names.setdefault(key, "move_" + key), gear=action == "gear_up",
                                   rotate=channel == "rotation", frames=[
                                       [frame["time"] / animation["length"],
                                        *[float(frame["data_points"][0][axis]) for axis in "xyz"]]
                                       for frame in frames]))


def turn(point):
    return [-point[0], point[1], -point[2]]


def visit(node, parent):
    if isinstance(node, str):
        item = items[node]
        if not item.get("export", True):
            return
        item["origin"] = turn(item["origin"])
        if item["type"] == "mesh":
            if item["name"] in ("wraparound_glass", "brow_glass", "quarter_glass"):
                windows.map_mesh(item)
            item["vertices"] = {key: turn(value) for key, value in item["vertices"].items()}
            mesh(parent, item, 1024, 1024)
        else:
            low, high = turn(item["from"]), turn(item["to"])
            item["from"] = list(map(min, low, high))
            item["to"] = list(map(max, low, high))
            item["rotation"] = turn(item.get("rotation", [0, 0, 0]))
            faces = item["faces"]
            for first, second in (("east", "west"), ("north", "south")):
                faces[first], faces[second] = faces[second], faces[first]
            for side in ("up", "down"):
                uv = faces[side]["uv"]
                faces[side]["uv"] = uv[2:] + uv[:2]
            part = cube(item)
            if item["name"] == "cabin_pane":
                windows.map_side(part)
            parent.setdefault("cubes", []).append(part)
        return
    group = groups[node["uuid"]]
    assert not any(group["rotation"])
    key = group["name"]
    if key.startswith(("Tilt_", "Rotor_", "Flap_", "Aileron_", "Ruddervator_", "Windshield_",
                       "Pilot_glass_", "Skylight_", "Door_glass_")):
        names[key] = "move_" + key
    bone = dict(name=names.get(key, key), parent=parent["name"], pivot=pivot(turn(group["origin"])))
    bones.append(bone)
    for child in node["children"]:
        visit(child, bone)


for node in model["outliner"]:
    visit(node, bones[0])
assert model["resolution"] == {"width": 1024, "height": 1024} and len(model["textures"]) == 1
description = dict(identifier="geometry.mv_75a", texture_width=1024, texture_height=1024,
                   visible_bounds_width=30, visible_bounds_height=16, visible_bounds_offset=[0, 3, 0])
save(BASELINE / "models/bedrock/vehicle/mv_75a.geo.json",
     {"format_version": "1.12.0", "minecraft:geometry": [dict(description=description, bones=bones)]})
save(assets / "poses/mv_75a.json", tracks)
windows.image.save(BASELINE / "textures/bedrock/vehicle/mv_75a.png")
bake("mv_75a", BASELINE, assets)
save(assets / "sbw/vehicles/mv_75a.json", {"Models": [dict(
    Model="xvp:models/bedrock/vehicle/mv_75a.geo.json", Texture="xvp:textures/bedrock/vehicle/mv_75a.png")]})

archive = ZipFile(sys.argv[2])


def weapon(vehicle, key):
    path = next(path for path in archive.namelist() if path.endswith(
        "/data/superbwarfare/sbw/vehicles/" + vehicle + ".json"))
    return json.loads(archive.read(path))["Weapons"][key]


cannon = weapon("ah_6", "Cannon")
standard = weapon("lav_150", "Cannon")
anti_air = weapon("lav_ad", "Cannon")
penetrator = {key: standard[key] for key in ("Icon", "Velocity", "Damage", "ExplosionDamage", "ExplosionRadius")}
grapeshot = next(entry["Override"] for entry in standard["AmmoType"]
                 if isinstance(entry, dict) and entry["Ammo"] == "superbwarfare:small_shell_gs")
airburst = {key: anti_air[key] for key in ("ShellType", "Velocity", "Gravity", "Damage", "ExplosionDamage",
                                          "ExplosionRadius", "ProjectileLife")}
airburst["Icon"] = anti_air["Icon"].replace("25mm", "20mm")
cannon["AmmoType"] = [cannon["AmmoType"]] + [
    dict(Ammo="superbwarfare:small_shell_" + kind, Override=dict(profile, Name="weapon.xvp.m197_" + kind))
    for kind, profile in (("ap", penetrator), ("gs", grapeshot), ("aa", airburst))
]
cannon.update(Name="weapon.xvp.m197", RPM=750, Crosshair="@VehicleCommonGunDynamic",
              ShootPos=dict(Transform="Barrel", Positions=[[0, 0, 1.42]], Directions=["Barrel"]))
nsm = weapon("happiest_ghast", "Main")
wolf = weapon("mi_28", "SeekMissile")
wolf.pop("ProjectileDummyInfo")
swarm = weapon("yx_100", "SwarmDrone")
ports = [(1.87, 0.98, -3.5), (1.87, 1.34, -3.5)]
ports.extend((1.25, 1.96, -round((44.3 + index * 3.9) / 16, 3)) for index in range(5))
for data, label, positions, directions in (
        (nsm, "nsm", [[1.94, 1.63, 1.81]], [[0, -0.15, 1]]),
        (wolf, "red_wolf", [[-1.77, 1.65, 1.98], [-2.14, 1.65, 1.98]], [[0, -0.15, 1]]),
        (swarm, "ale", [[sign * lateral, height, depth] for lateral, height, depth in ports for sign in (1, -1)],
         [[0, 0, -1] if index < 4 else [1 if index % 2 == 0 else -1, 0, 0] for index in range(14)])):
    data.update(Name="weapon.xvp." + label, Magazine=len(positions))
    if label in ("nsm", "red_wolf"):
        data["UseNacelleCamera"] = True
    data["ShootPos"].update(Transform="Vehicle", Positions=positions, Directions=directions,
                            ViewDirection="Passenger", ShootPositionForHud=[0, 2.6, 7.7])
    for info in [data] + [ammo["Override"] for ammo in data["AmmoType"] if "Override" in ammo]:
        info["SeekWeaponInfo"]["SeekDirection"] = "ClientCamera"

vehicle = json.loads((vehicles / "v_22.json").read_text())
# The transport's retractable IDWS has no counterpart on the MV-75A.
for field in tuple(vehicle):
    if field.startswith("PassengerWeaponStation"):
        del vehicle[field]
vehicle.update(TurretPos=[0, 0.458, 6.692], BarrelPos=[0, 0, 0], TurretControllerIndex=1,
               TurretTurnSpeed=[15, 15], TurretPitchRange=[-55, 10], TurretYawRange=[-110, 110],
               Weapons=dict(Cannon=cannon, NSM=nsm, RedWolf=wolf, SwarmDrone=swarm),
               TerrainCompat=[[1.54, 0, -1.93], [-1.54, 0, -1.93], [0, 0, 4.27]],
               RotateOffsetHeight=1.8, HasDecoy=True, Seats=[])
vehicle["OBB"] = [dict(Position=[0, 1.88, 0], Size=[1.12, 1.06, 4.4]),
                  dict(Position=[0, 1.48, 5.58], Size=[1, 0.9, 1.62]),
                  dict(Position=[0, 2.6, -6.65], Size=[0.6, 0.55, 2.7]),
                  dict(Position=[0, 3.2, 0.65], Size=[6.8, 0.21, 0.9])]
for sign in (1, -1):
    vehicle["OBB"].append(dict(Position=[sign * 7.39, 3.37, 1], Size=[0.6, 0.62, 1.7], Part="MainEngine"))
centers = {group["name"]: group["origin"] for group in groups.values()}
for station in ["Crew_station", "Operator_seat", "Jumpseat"] + [f"Seat_0{index}" for index in range(1, 5)]:
    for side in (("L", "R") if station == "Crew_station" else ("R", "L")):
        lateral, height, depth = [round(value / 16, 3) for value in centers[station + "_" + side]]
        index = len(vehicle["Seats"])
        seat = dict(Transform="Vehicle", Position=[lateral, 0.93 if index < 2 else 0.9, depth],
                    IsEnclosed=True, HidePassenger=False, BanHand=True, CanRotateHead=index != 0,
                    DismountInfo=dict(Transform="Vehicle", Position=[2.6 if lateral > 0 else -2.6, 0.2, 1.6]),
                    CameraPos=dict(Transform="Vehicle", UseFixedCameraPos=True, Position=[lateral, 2.15, depth]))
        if index >= 2:
            facing = 180 if station == "Jumpseat" else (-90 if lateral > 0 else 90)
            seat.update(Orientation=facing, RotateWithVehicle=True)
        if index < 4:
            seat.update(Weapons=[["NSM", "RedWolf"], ["Cannon", "NSM", "RedWolf"],
                                 ["SwarmDrone"], ["SwarmDrone"]][index],
                        Sensitivity=[0, 0, 0] if index == 0 else [0.6, 0.8, 0.9], HasThermalImaging=True)
            seat["CameraPos"]["ZoomPosition"] = [0, 1.15, 7.85] if index < 2 else [0, 4, -4]
        if index == 0:
            seat.update(Pose="Pilot")
            seat["CameraPos"].update(UseAircraftCamera=True, AircraftCameraPos=[0, 5, -18])
        if index == 1:
            seat.update(MinPitch=-55, MaxPitch=10, MinYaw=-110, MaxYaw=110)
            seat["CameraPos"]["ZoomDirection"] = "Barrel"
        vehicle["Seats"].append(seat)
(vehicles / "mv_75a.json").write_text(json.dumps(vehicle, indent=2) + "\n", encoding="utf8")
