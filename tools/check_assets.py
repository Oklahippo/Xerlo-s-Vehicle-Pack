# SPDX-License-Identifier: GPL-3.0-only
"""Check XVP assets without Minecraft, or verify the built release JAR."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VEHICLES = {"kurganets_25": (11, 4), "borsuk": (9, 2), "mi_35m": (10, 8), "rah_66": (2, 6), "abd_100": (6, 6)}


def check(read):
    def load(path):
        return json.loads(read(path))

    for lang in ("en_us", "zh_cn"):
        keys = load(f"assets/xvp/lang/{lang}.json")
        for name in VEHICLES:
            assert keys[f"entity.xvp.{name}"]

    for name, (seats, missiles) in VEHICLES.items():
        recipe = load(f"data/xvp/recipe/{name}.json")
        assert recipe["result"]["entity"] == f"xvp:{name}", name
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

        def stores(key, prefix, count):
            weapon = data["Weapons"][key]
            assert weapon["Magazine"] == count == len(weapon["ShootPos"]["Positions"])
            assert weapon["ShootPos"]["BoundUpWithAmmoAmount"]
            for index in range(count):
                assert f"move_{prefix}{index}" in bones, (name, prefix, index)

        if name == "rah_66":
            triangles = rotated = 0
            for bone in bones.values():
                for cube in bone.get("cubes", []):
                    assert min(cube["size"]) > 0
                    triangles += 2 * len(cube["uv"])
                    if any(cube.get("rotation", [])):
                        assert len(cube["pivot"]) == 3
                        rotated += 1
                if "poly_mesh" not in bone:
                    continue
                mesh = bone["poly_mesh"]
                for poly in mesh["polys"]:
                    assert len(poly) in (3, 4)
                    assert len({v[0] for v in poly}) == len(poly)
                    for vertex in poly:
                        assert len(vertex) == 3
                        for index, field in zip(vertex, ("positions", "normals", "uvs")):
                            assert 0 <= index < len(mesh[field]), bone["name"]
                    triangles += len(poly) - 2
            assert bones["move_tail"]["parent"] == "move_empennage"
            assert len(bones["move_tail"]["cubes"]) == 8
            for side in (-1,1):
                assert bones[f"move_fold{side}"]["parent"] == f"move_cover{side}"
            assert rotated and "poly_mesh" in bones["base"]
            for side in (-1, 1):
                for part in ("cradle", "taildoors", "bay", "gear", "cover", "fairing"):
                    assert bones[f"move_{part}{side}"]["parent"] == "base"
            for key in ("base", "move_frontdoor", "move_backdoor"):
                pane = bones["move_pane_" + key]
                assert pane["parent"] == key
                faces = pane["poly_mesh"]["polys"]
                assert len(faces) == len({frozenset(v[0] for v in poly) for poly in faces})
            for weapon, prefix in (("DriverMissile", "at"), ("AirMissile", "air"), ("Rocket", "rocket")):
                for i, pos in enumerate(data["Weapons"][weapon]["ShootPos"]["Positions"]):
                    pivot = bones[f"move_{prefix}{i}"]["pivot"]
                    x, y = pivot[0]/16, pivot[1]/16
                    if prefix == "at":
                        side = 1 if x > 0 else -1
                        assert bones[f"move_rail{side}"]["parent"] == f"move_bay{side}"
                        x, y = side * (.91 + 1.41 - y), 1.41 + abs(x) - .91
                    assert abs(x - pos[0]) < .0001 and abs(y - pos[1]) < .0001
            assert 0 < triangles, (name, triangles)
            print(f"RAH-66 full mesh: {triangles} triangles")
            for seat, primary in zip(data["Seats"], ("Rocket", "Cannon")):
                assert seat["Weapons"] == [primary, "DriverMissile", "AirMissile"]
            stores("DriverMissile", "at", missiles)
            stores("AirMissile", "air", 4)
            stores("Rocket", "rocket", 38)
            assert bones["barrel"]["parent"] == "turret"
            for i in range(6):
                assert bones[f"move_at{i}"]["parent"] == f"move_rail{1 if i % 2 else -1}"
            for key in ("frontdoor", "backdoor", "tailgear", "main", "tail"):
                assert "move_" + key in bones
        elif name == "mi_35m":
            for seat in data["Seats"][:2]:
                assert "DriverMissile" in seat["Weapons"]
            stores("DriverMissile", "round", missiles)
            stores("Rocket", "rocket", 40)
            positions = data["Weapons"]["DriverMissile"]["ShootPos"]["Positions"]
            assert min(p[1] for p in positions[:4]) > max(p[1] for p in positions[4:])
        else:
            stores("Missile", "round", missiles)
            for side in "LR":
                for i in range(100):
                    assert bones[f"trackRot{side}{i}"]["parent"] == f"trackMov{side}{i}"
        if name in ("borsuk", "abd_100"):
            missile = data["Weapons"]["Missile"]
            assert missile["Projectile"] == ("superbwarfare:javelin_missile" if name == "borsuk"
                                              else "xvp:loitering_munition")
            for key in (["Missile"] if name == "borsuk" else ["Missile", "SwarmDrone"]):
                seek = data["Weapons"][key]["SeekWeaponInfo"]
                assert seek["OnlyLockEntity"] and seek["MaxTargetHeight"] == 114514
        if name == "abd_100":
            crew = data["Seats"]
            assert crew[0]["Weapons"] == ["Cannon", "MachineGun"] and not crew[5].get("Weapons")
            for seat in crew[1:5]:
                assert seat["Weapons"] == ["SwarmDrone", "Missile"]
                view = seat["CameraPos"]
                assert view["Position"][1] < 1.84 and view["ZoomPosition"][1] > 3.5
            drone = data["Weapons"]["SwarmDrone"]
            assert drone["Magazine"] == 2 and drone["AmmoType"][0]["Ammo"] == "superbwarfare:swarm_drone"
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
            tracks = load("assets/xvp/animations/abd_100.json")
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
            metadata = jar.read("META-INF/neoforge.mods.toml").decode()
            assert 'modId = "xvp"' in metadata and "${" not in metadata
            check(jar.read)
