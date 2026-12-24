# SPDX-License-Identifier: GPL-3.0-only
"""Check XVP assets without Minecraft, or verify the built release JAR."""
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VEHICLES = {"kurganets_25": (11, 4), "borsuk": (9, 2), "mi_35m": (10, 8), "rah_66": (2, 6), "zbd_100": (6, 6), "kf51": (3, 4)}
VEHICLES["comanche_beast"] = (2, 6)
VEHICLES["v_22"] = (18, 0)
VEHICLES["osprey_hawk"] = (18, 8)
VEHICLES["mv_75a"] = (14, 3)
WHEELS = {"kurganets_25": 9, "borsuk": 8, "zbd_100": 8, "kf51": 9}


def check_geometry(name, bones):
    faces = triangles = 0
    for key, bone in bones.items():
        for cube in bone.get("cubes", []):
            assert all(math.isfinite(value) and value > 0 for value in cube["size"]), (name, key)
            count = len(cube["uv"]) if isinstance(cube["uv"], dict) else 6
            faces += count
            triangles += 2 * count
        mesh = bone.get("poly_mesh")
        if not mesh:
            continue
        fields = ("positions", "normals", "uvs")
        for field in fields:
            assert all(math.isfinite(value) for row in mesh[field] for value in row), (name, key, field)
        for poly in mesh["polys"]:
            assert len(poly) in (3, 4), (name, key)
            corners = poly[:3] if len(poly) == 4 and poly[2] == poly[3] else poly
            assert len({vertex[0] for vertex in corners}) == len(corners), (name, key)
            for vertex in corners:
                assert len(vertex) == 3
                for index, field in zip(vertex, fields):
                    assert 0 <= index < len(mesh[field]), (name, key, field)
            faces += 1
            triangles += len(corners) - 2
    print(f"{name}: {faces} faces, {triangles} triangle equivalents, {len(bones)} bones")


def check_tracks(name, bones):
    expected = {f"trackMov{side}{index}" for side in "LR" for index in range(40)}
    assert {key for key in bones if key.startswith(("trackMov", "trackRot"))} == expected, name
    for side in "LR":
        first = bones[f"trackMov{side}0"]
        for index in range(40):
            link = bones[f"trackMov{side}{index}"]
            assert link["parent"] == "root" and link["pivot"] == first["pivot"]
            assert link["cubes"] == first["cubes"]
        belt, cleat = first["cubes"]
        assert belt["size"][2] == 6 and cleat["size"][2] < 6
        for cube in (belt, cleat):
            assert math.isclose(cube["origin"][2] + cube["size"][2] / 2, first["pivot"][2])
        for index in range(WHEELS.get(name, 0)):
            wheel = bones[f"wheel{side}{index}"]
            assert wheel["poly_mesh"]["polys"]
            assert bool(wheel.get("cubes")) == (name == "kf51")


def check(read):
    def load(path):
        return json.loads(read(path))

    for lang in ("en_us", "zh_cn"):
        keys = load(f"assets/xvp/lang/{lang}.json")
        for name in VEHICLES:
            assert keys[f"entity.xvp.{name}"]

    for name, (seats, missiles) in VEHICLES.items():
        recipe_path = f"data/xvp/recipes/{name}.json"
        if name in ("comanche_beast", "mv_75a"):
            try:
                read(recipe_path)
            except (FileNotFoundError, KeyError):
                pass
            else:
                raise AssertionError(recipe_path)
        else:
            recipe = load(recipe_path)
            assert recipe["result"]["entity"] == f"xvp:{name}", name
            assert all("#c:" not in item for item in recipe["inputs"]), name
            assert any("#forge:storage_blocks/steel" in item for item in recipe["inputs"]), name
        data = load(f"data/xvp/sbw/vehicles/{name}.json")
        assert len(data["Seats"]) == seats, name
        for seat in data["Seats"]:
            if "Sensitivity" in seat:
                assert len(seat["Sensitivity"]) == 3, name
            assert seat["BanHand"] and not seat["HidePassenger"], name
            for weapon in seat.get("Weapons", []):
                assert weapon in data["Weapons"], (name, weapon)

        model = load(f"assets/xvp/sbw/vehicles/{name}.json")["Models"][0]
        for field in ("Model", "Texture"):
            assert model[field].startswith("xvp:"), model[field]
        assert read("assets/xvp/" + model["Texture"][4:]).startswith(b"\x89PNG")
        geometry = load("assets/xvp/" + model["Model"][4:])["minecraft:geometry"][0]
        bones = {b["name"]: b for b in geometry["bones"]}
        assert len(bones) == len(geometry["bones"]), name
        for bone in bones.values():
            assert bone.get("parent", "root") in bones, bone["name"]
        check_geometry(name, bones)
        if name in ("v_22", "mv_75a", "osprey_hawk"):
            pilot, copilot = data["Seats"][:2]
            assert pilot["Position"][0] > 0 > copilot["Position"][0]
            for seat in (pilot, copilot):
                assert seat["CameraPos"]["Position"][0] == seat["Position"][0]
            for index, seat in enumerate(data["Seats"][2:], 2):
                inward = 90 if seat["Position"][0] > 0 else -90
                expected = inward if name != "mv_75a" else (180 if index in (4, 5) else -inward)
                assert seat["Orientation"] == expected and seat["RotateWithVehicle"], (name, index)
        if name == "mv_75a":
            rounds = data["Weapons"]["Cannon"]["AmmoType"]
            assert [entry if isinstance(entry, str) else entry["Ammo"] for entry in rounds] == [
                "superbwarfare:small_shell_" + kind for kind in ("he", "ap", "gs", "aa")]
            assert rounds[2]["Override"]["ProjectileAmount"] > 1 and rounds[3]["Override"]["ShellType"] == "AA"
            for side in ("L", "R"):
                window = bones[f"move_Door_glass_{side}1"]["cubes"][0]
                assert set(window["uv"]) == {"east" if window["origin"][0] < 0 else "west"}
            assert bones["barrel"]["parent"] == "turret"
            assert [seat.get("Weapons", []) for seat in data["Seats"]] == [
                ["NSM", "RedWolf"], ["Cannon", "NSM", "RedWolf"], ["SwarmDrone"], ["SwarmDrone"]
            ] + [[] for _ in range(10)]
            for key, count in (("NSM", 1), ("RedWolf", 2), ("SwarmDrone", 14)):
                weapon = data["Weapons"][key]
                if key in ("NSM", "RedWolf"):
                    assert weapon["UseNacelleCamera"]
                assert weapon["SeekWeaponInfo"]["SeekDirection"] == "ClientCamera"
                for ammo in weapon["AmmoType"]:
                    if "Override" in ammo:
                        assert ammo["Override"]["SeekWeaponInfo"]["SeekDirection"] == "ClientCamera"
                assert weapon["Magazine"] == len(weapon["ShootPos"]["Positions"]) == count
            for track in load("assets/xvp/poses/mv_75a.json"):
                assert track["bone"] in bones
                times = [frame[0] for frame in track["frames"]]
                assert times == sorted(set(times)) and times[0] == 0 and times[-1] == 1
            continue
        if name in ("v_22", "osprey_hawk"):
            assert bones["move_entry_glass"]["parent"] == "move_door_upper"
            for track in load("assets/xvp/poses/v_22.json"):
                assert track["bone"] in bones and len(track["frames"]) > 1
            assert data["EngineType"] == "Helicopter"
            for side in ("L", "R"):
                assert bones[f"move_rotor_{side}"]["parent"] == f"mast_{side}"
                assert bones[f"mast_{side}"]["parent"] == f"move_nacelle_{side}"
            assert data["PassengerWeaponStationControllerIndex"] == 2
            assert data["Seats"][2]["Weapons"] == ["PassengerMachineGun"]
            assert data["Weapons"]["PassengerMachineGun"]["ShootPos"]["Transform"] == "WeaponStationBarrel"
            assert bones["move_idws_spin"]["parent"] == "move_idws_pitch"
            assert len(bones["move_idws_spin"]["poly_mesh"]["polys"]) == 6 * 8 + 3 * 10
            assert len(bones["move_idws_pitch"]["poly_mesh"]["polys"]) == 2 * 10
            assert bones["move_idws_pitch"]["parent"] == "move_idws_yaw"
            pivot = bones["move_idws_pitch"]["pivot"]
            assert bones["move_idws_spin"]["pivot"] == pivot
            assert pivot[0] > 0 and pivot[0] / 16 == data["PassengerWeaponStationBarrelPos"][0]
            assert bones["move_idws_yaw"]["parent"] == "root"
            assert not any(seat["Weapons"] for seat in data["Seats"][3:])
            if name == "v_22":
                assert set(data["Weapons"]) == {"PassengerMachineGun"}
                continue

        if name in ("kurganets_25", "rah_66", "comanche_beast", "osprey_hawk", "mi_35m"):
            key = "Missile" if name == "kurganets_25" else "DriverMissile"
            weapon = data["Weapons"][key]
            assert weapon["SeekWeaponInfo"]["SeekTime"] == 0
            base = data["Weapons"]["@Missile"] if name == "mi_35m" else weapon
            assert base["Projectile"] == "superbwarfare:wire_guide_missile"
            assert base["AmmoType"] == "superbwarfare:medium_anti_ground_missile"
            if name != "mi_35m":
                assert base["RPM"] == 1200 and base["HeatPerShoot"] == 0
        if name in ("borsuk", "kf51"):
            spike = data["Weapons"]["Missile"]
            assert spike["AmmoType"] == spike["Projectile"] == "superbwarfare:javelin_missile"
            assert (spike["Damage"], spike["ExplosionDamage"], spike["ExplosionRadius"]) == (650, 120, 9)

        def stores(key, prefix, count):
            weapon = data["Weapons"][key]
            assert weapon["Magazine"] == count == len(weapon["ShootPos"]["Positions"])
            assert weapon["ShootPos"]["BoundUpWithAmmoAmount"]
            for index in range(count):
                assert f"move_{prefix}{index}" in bones, (name, prefix, index)

        if name == "osprey_hawk":
            lens = bones["nose_sensor"]["pivot"]
            assert abs(lens[2] - bones["turret"]["pivot"][2]) < .001
            assert abs(copilot["CameraPos"]["ZoomPosition"][1] - lens[1] / 16) < .001
            for index, side in enumerate("LR"):
                assert abs(bones[f"move_air{index}"]["pivot"][0]) > abs(bones[f"9X_rail_{side}"]["pivot"][0])
            assert data["TurretControllerIndex"] == 1 and bones["barrel"]["parent"] == "turret"
            assert bones["move_cluster"]["parent"] == "barrel"
            assert pilot["Weapons"] == ["Rocket", "DriverMissile", "AirMissile"]
            assert copilot["Weapons"] == ["Cannon", "DriverMissile", "AirMissile"]
            stores("DriverMissile", "at", missiles)
            for key in ("DriverMissile", "AirMissile"):
                assert not data["Weapons"][key]["UseNacelleCamera"]
            stores("AirMissile", "air", 2)
            stores("Rocket", "rocket", 38)
            for weapon in ("Rocket", "AirMissile", "DriverMissile"):
                points = data["Weapons"][weapon]["ShootPos"]["Positions"]
                assert all(point and len(point) == 3 for point in points)
                assert len(set(map(tuple, points))) == len(points)
                assert all(point[0] * (-1) ** index > 0 for index, point in enumerate(points))
            continue
        if name in ("rah_66", "comanche_beast"):
            winged = name == "comanche_beast"
            assert ("06_stub_wings" in bones) == winged
            assert any(box["Size"][0] == 2.565 for box in data["OBB"]) == winged
            for crew in ("pilot", "observer"):
                assert bones["move_hud_" + crew]["parent"] == crew
            if not winged:
                assert not any(key.startswith(("move_rocket", "move_air", "M261_", "ATAS_", "loadout_")) for key in bones)
                assert set(data["Weapons"]) == {"DriverMissile", "Cannon"}
            tracks = load("assets/xvp/poses/rah_66.json")
            durations = {"gear_open": 48, "bay_open": 32, "canopy_open": 27, "cannon_deploy": 48}
            assert {t["action"] for t in tracks} == set(durations)
            for track in tracks:
                assert track["bone"] in bones
                times = [frame[0] for frame in track["frames"]]
                assert len(times) > 1 and times == sorted(set(times))
                assert 0 <= times[0] < times[-1] <= durations[track["action"]]
            assert bones["barrel"]["parent"] == "turret"
            assert bones["turret"]["parent"] == "move_gun_lift"
            for key in ("main_rotor", "fenestron", "tail_fork"):
                assert "move_" + key in bones
            for key in ("03_clear_canopy", "canopy_front_L", "canopy_rear_L"):
                pane = bones["move_pane_" + key]
                assert pane["parent"] == (key if key.startswith("03") else "move_" + key)
                assert all(u >= .5 for u, v in pane["poly_mesh"]["uvs"])
            for seat, primary in zip(data["Seats"], ("Rocket", "Cannon")):
                expected = [primary, "DriverMissile", "AirMissile"] if winged else (["Cannon"] if primary == "Cannon" else []) + ["DriverMissile"]
                assert seat["Weapons"] == expected
                assert seat["CameraPos"]["ZoomPosition"][2] > 83.44 / 16
            assert data["Seats"][0]["CameraPos"]["ZoomPosition"] == data["Seats"][1]["CameraPos"]["ZoomPosition"]
            for weapon, prefix, count in (("DriverMissile", "at", missiles), ("AirMissile", "air", 2),
                                          ("Rocket", "rocket", 38)):
                if not winged and weapon != "DriverMissile":
                    continue
                stores(weapon, prefix, count)
                spec = data["Weapons"][weapon]
                if prefix != "rocket":
                    assert spec["SeekWeaponInfo"]["OnlyLockEntity"]
                    assert (spec["Projectile"] == "superbwarfare:wire_guide_missile") == (weapon == "DriverMissile")
                for i, pos in enumerate(spec["ShootPos"]["Positions"]):
                    mount = bones[f"move_{prefix}{i}"]
                    if prefix == "at":
                        side = "L" if i % 2 == 0 else "R"
                        assert mount["parent"] == "move_rack_" + side
                        assert bones[mount["parent"]]["parent"] == "move_bay_door_" + side
                        assert abs(pos[0]) > 1 and pos[0] * mount["pivot"][0] > 0
                    else:
                        assert all(abs(mount["pivot"][j] / 16 - pos[j]) < .00001 for j in (0, 1))
        elif name == "mi_35m":
            for section, count in (("hull", 4), ("door_upper_port", 2), ("door_upper_starboard", 2)):
                pane = bones["move_pane_" + section]
                assert pane["parent"] == ("hull" if section == "hull" else "move_" + section)
                assert len(pane["cubes"]) == count
                for window in pane["cubes"]:
                    outward = "east" if window["origin"][0] < 0 else "west"
                    assert set(window["uv"]) == {outward}
                    assert window["uv"][outward]["uv"][0] < 448
            for section in ("glass_front", "glass_rear", "nose_hatch", "pilot_hatch"):
                glass = bones["move_pane_" + section]["poly_mesh"]
                assert glass["polys"] and all(uv[0] < 448 / 512 for uv in glass["uvs"])
                assert len({v[2] for face in glass["polys"] for v in face}) > 2
                if section.startswith("glass_"):
                    assert "poly_mesh" not in bones[section]
            for seat in data["Seats"][:2]:
                assert "DriverMissile" in seat["Weapons"]
            stores("DriverMissile", "round", missiles)
            stores("Rocket", "rocket", 40)
            positions = data["Weapons"]["DriverMissile"]["ShootPos"]["Positions"]
            assert min(p[1] for p in positions[:4]) > max(p[1] for p in positions[4:])
        else:
            stores("Missile", "round", missiles)
            check_tracks(name, bones)
        if name == "kf51":
            for weapon in ("Cannon", "MachineGun", "PassengerMachineGun"):
                assert data["Weapons"][weapon]["Crosshair"] == "@VehicleCommonGunDynamic"
            assert [seat.get("Weapons", []) for seat in data["Seats"]] == [
                ["Cannon", "MachineGun", "Missile"], ["PassengerMachineGun"], []]
            sight = data["Seats"][0]["CameraPos"]
            assert sight["Position"] == sight["ZoomPosition"]
            assert bones["passengerWeaponStationPitch"]["parent"] == "passengerWeaponStationYaw"
            assert bones["barrel"]["parent"] == "turret"
            for index in range(4):
                missile = bones[f"move_round{index}"]
                assert missile["parent"] == "move_launcher" and missile["cubes"] and missile["poly_mesh"]
            reference = load("data/xvp/sbw/vehicles/borsuk.json")["Weapons"]["Missile"]
            for key, value in reference.items():
                if key not in ("Magazine", "ShootPos"):
                    assert data["Weapons"]["Missile"][key] == value, key
            durations = {"reload": data["Weapons"]["Cannon"]["EmptyReloadTime"],
                         "launcher_deploy": 36, "hatches_open": 30}
            poses = load("assets/xvp/poses/kf51.json")
            assert len(poses) == 10
            for track in poses:
                assert track["bone"] in bones
                assert track["frames"][-1][0] == durations[track["action"]]
                assert all(end[0] > start[0] for start, end in zip(track["frames"], track["frames"][1:]))
        if name == "borsuk":
            pane = bones["move_pane_ramp"]
            assert pane["parent"] == "move_ramp"
            assert set(pane["cubes"][0]["uv"]) == {"south"}
        if name in ("borsuk", "zbd_100"):
            missile = data["Weapons"]["Missile"]
            assert missile["Projectile"] == ("superbwarfare:javelin_missile" if name == "borsuk"
                                              else "xvp:loitering_munition")
            for key in (["Missile"] if name == "borsuk" else ["Missile", "SwarmDrone"]):
                seek = data["Weapons"][key]["SeekWeaponInfo"]
                assert seek["OnlyLockEntity"] and not seek["CanGuidedByRadar"]
                assert seek["MaxTargetHeight"] == 2
        if name == "zbd_100":
            for side, outward in (("L", "west"), ("R", "east")):
                plates = bones["skirts_" + side]["cubes"]
                decals = [cube for cube in plates if set(cube["uv"]) == {outward}]
                assert len(decals) == 1
                assert decals[0]["uv"][outward]["uv_size"] == [256, 256]
            crew = data["Seats"]
            assert crew[0]["Weapons"] == ["Cannon", "MachineGun"] and not crew[5].get("Weapons")
            for seat in crew[1:5]:
                assert seat["Weapons"] == ["SwarmDrone", "Missile"]
                view = seat["CameraPos"]
                assert view["Position"][1] < 1.84 and view["ZoomPosition"][1] > 3.5
            drone = data["Weapons"]["SwarmDrone"]
            assert drone["Magazine"] == 2 and drone["AmmoType"][0]["Ammo"] == "superbwarfare:swarm_drone"
            assert missile["AmmoType"][0]["Ammo"] == "superbwarfare:javelin_missile"
            assert missile["Damage"] == drone["Damage"] == 650
            assert drone["EmptyReloadTime"] >= 109 + 28
            for weapon in (missile, drone):
                assert (weapon["ExplosionDamage"], weapon["ExplosionRadius"]) == (120, 9)
            assert bones["barrel"]["parent"] == "turret"
            assert missile["ShootPos"]["Directions"] == [[0, 1, 0]]
            for weapon, suffixes in ((missile, [f"round{i}" for i in range(6)]),
                                     (drone, ["drone_L", "drone_R"])):
                mount = weapon["ShootPos"]
                assert mount["BoundUpWithAmmoAmount"] and len(mount["Positions"]) == len(suffixes)
                for suffix, pos in zip(suffixes, mount["Positions"]):
                    x, y, z = bones["move_" + suffix]["pivot"]
                    assert abs(x / 16 - pos[0]) < 1e-5 and abs(z / 16 + pos[2]) < 1e-5
                    assert pos[1] > 2
                path = weapon["Projectile"].split(":")[1]
                assert load(f"assets/xvp/models/bedrock/projectile/{path}.geo.json")["minecraft:geometry"]
            tracks = load("assets/xvp/poses/zbd_100.json")
            flight = load("assets/xvp/animations/bedrock/projectile/heavy_drone.animation.json")
            assert len(flight["animations"]["animation.projectile.idle"]["bones"]) == 4
            for name_key, track in tracks.items():
                assert "move_" + name_key in bones
                times = [f[0] for f in track["frames"]]
                assert len(times) > 1 and times == sorted(set(times))
            assert tracks["vls_lid"]["frames"][-1][0] == 28
            for side in "LR":
                assert tracks["platform_" + side]["frames"][-1][0] == 109
        if name == "kurganets_25":
            assert bones["cabin"]["parent"] == "base"
            for i, suffix in enumerate(("R2", "L2", "R1", "L1")):
                assert bones[f"canister_{suffix}"]["parent"] == f"move_round{i}"
        print(f"OK {name}: {seats} seats, {missiles} anti-tank missiles")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    if len(sys.argv) == 1:
        check(lambda path: (ROOT / "src/main/resources" / path).read_bytes())
    else:
        with ZipFile(sys.argv[1]) as jar:
            assert jar.testzip() is None
            assert "tech/xvp/XvpMod.class" in jar.namelist()
            assert not any("Probe.class" in n for n in jar.namelist())
            metadata = jar.read("META-INF/mods.toml").decode()
            assert 'modId = "xvp"' in metadata and "${" not in metadata
            assert 'versionRange = "[0.8.9.2]"' in metadata
            assert 'versionRange = "[1.20.1]"' in metadata and 'modId = "forge"' in metadata
            assert "得罗载具包" in metadata
            assert "META-INF/neoforge.mods.toml" not in jar.namelist()
            assert json.loads(jar.read("pack.mcmeta"))["pack"]["pack_format"] == 15
            assert all(int.from_bytes(jar.read(n)[6:8], "big") == 61
                       for n in jar.namelist() if n.endswith(".class"))
            check(jar.read)
