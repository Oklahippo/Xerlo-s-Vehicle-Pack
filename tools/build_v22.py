"""Export the MV-22 Detail model, cabin seats and articulated parts."""
import json
from pathlib import Path
import sys

from bake_vehicle_light import BASELINE, bake
from bedrock_parts import cube, mesh, pivot, save
from tiltrotor_glass import Windows
from osprey_idws import configure as configure_idws

source = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
hawk = any(group["name"] == "Hawk_turret" for group in source["groups"])
vehicle_id = "osprey_hawk" if hawk else "v_22"
if hawk:
    from hawk_stores import reshape
    reshape(source)
windows = Windows(source)
assets = Path(__file__).resolve().parents[1] / "src/main/resources/assets/xvp"
elements = {item["uuid"]: item for item in source["elements"]}
groups = {group["uuid"]: group for group in source["groups"]}
bones = [dict(name="root", pivot=[0, 0, 0])]
windshield = dict(name="move_windshield", parent="root", pivot=[0, 0, 0])
bones.append(windshield)
door_glass = dict(name="move_entry_glass", parent="move_door_upper", pivot=[0, 0, 0])
tracks = []
seats = []
for animation in source["animations"]:
    action = animation["name"]
    if action not in ("osprey.gear_up", "osprey.door_open", "osprey.ramp_open"):
        continue
    for animator in animation["animators"].values():
        for channel in ("rotation", "position"):
            frames = sorted((frame for frame in animator["keyframes"] if frame["channel"] == channel),
                            key=lambda frame: frame["time"])
            if frames:
                tracks.append(dict(bone="move_" + animator["name"], gear=action == "osprey.gear_up",
                                   rotate=channel == "rotation", frames=[
                                       [frame["time"] / animation["length"],
                                        *[float(frame["data_points"][0][axis]) for axis in "xyz"]]
                                       for frame in frames]))
width, height = source["resolution"]["width"], source["resolution"]["height"]
assert len(source["textures"]) == 1


def visit(node, parent):
    if isinstance(node, str):
        item = elements[node]
        if item.get("export", True):
            if item["type"] == "mesh":
                if item["name"].endswith("__glass"):
                    windows.map_mesh(item)
                    parent = door_glass if parent["name"] == "move_door_upper" else windshield
                mesh(parent, item, width, height)
            else:
                assert item["type"] == "cube"
                if item["name"] in ("seat_pan__cushion", "canvas__cushion"):
                    lateral, _, depth = item["origin"]
                    seats.append((item["name"] == "canvas__cushion", -lateral / 16, item["to"][1] / 16, -depth / 16))
                parent.setdefault("cubes", []).append(cube(item))
        return
    group = groups[node["uuid"]]
    name = group["name"]
    if hawk:
        name = {"Hawk_turret": "turret", "M197_pitch": "barrel", "M197_cluster": "move_cluster"}.get(name, name)
    if name.startswith(("nacelle_", "rotor_", "leg_", "bay_", "nose_cover_", "ramp_", "flaperon_",
                        "door_", "elevator", "rudder_")):
        name = "move_" + name
    bone = dict(name=name, parent=parent["name"], pivot=pivot(group["origin"]))
    pitch, yaw, roll = group.get("rotation", [0, 0, 0])
    if pitch or yaw or roll:
        bone["rotation"] = [-pitch, -yaw, roll]
    bones.append(bone)
    for child in node["children"]:
        visit(child, bone)


for node in source["outliner"]:
    visit(node, bones[0])
bones.append(door_glass)
if hawk:
    from hawk_stores import equip
    assert tracks == json.loads((assets / "poses/v_22.json").read_bytes())
    weapons = equip(bones, windows.image, BASELINE, assets)
else:
    save(assets / "poses/v_22.json", tracks)
description = dict(identifier="geometry." + vehicle_id, texture_width=width, texture_height=height,
                   visible_bounds_width=29, visible_bounds_height=18, visible_bounds_offset=[0, 4, 0])
save(BASELINE / f"models/bedrock/vehicle/{vehicle_id}.geo.json",
     {"format_version": "1.12.0", "minecraft:geometry": [dict(description=description, bones=bones)]})
windows.image.save(BASELINE / f"textures/bedrock/vehicle/{vehicle_id}.png")
bake(vehicle_id, BASELINE, assets)
path = assets.parents[1] / "data/xvp/sbw/vehicles/v_22.json"
vehicle = json.loads(path.read_text(encoding="utf8"))
vehicle["TerrainCompat"] = [[1.73, 0, -1.54], [-1.73, 0, -1.54], [0, 0, 6.14]]
vehicle["Seats"] = []
assert len(seats) == 18
for index, (cabin, lateral, height, depth) in enumerate(sorted(seats, key=lambda seat: (
        seat[0], -seat[3], seat[1] if seat[0] else -seat[1]))):
    camera = dict(Transform="Vehicle", UseFixedCameraPos=True,
                  Position=[round(lateral, 3), round(height + 0.73, 3), round(depth + (0 if cabin else 0.18), 3)])
    seat = dict(IsEnclosed=True, Transform="Vehicle", CameraPos=camera, CanRotateHead=index != 0,
                Position=[round(lateral, 3), round(height - 0.44, 3), round(depth, 3)],
                HidePassenger=False, BanHand=True, Weapons=[],
                DismountInfo=dict(Transform="Vehicle", Position=[-2.5, 0.15, 3.5] if depth > 0 else [0, 0.2, -8]))
    if not cabin:
        seat["Pose"] = "Pilot"
    else:
        seat.update(Orientation=90 if lateral > 0 else -90, RotateWithVehicle=True)
    if index == 0:
        camera.update(UseAircraftCamera=True, AircraftCameraPos=[0, 5, -18])
        seat["Sensitivity"] = [0, 0, 0]
    vehicle["Seats"].append(seat)
if hawk:
    from hawk_stores import configure
    # Reinstall IDWS after the Hawk-specific loadout, just as on first export.
    vehicle = {key: value for key, value in vehicle.items() if not key.startswith("PassengerWeaponStation")}
    configure(vehicle, weapons, bones)
    path = path.with_name(vehicle_id + ".json")
    save(assets / f"sbw/vehicles/{vehicle_id}.json", dict(Models=[dict(
        Model=f"xvp:models/bedrock/vehicle/{vehicle_id}.geo.json",
        Texture=f"xvp:textures/bedrock/vehicle/{vehicle_id}.png")]))
path.write_text(json.dumps(vehicle, indent=2) + "\n", encoding="utf8")
configure_idws(vehicle_id)
