# SPDX-License-Identifier: GPL-3.0-only
"""Check XVP assets without Minecraft, or verify the built release JAR."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VEHICLES = {"kurganets_25": (11, 4), "borsuk": (9, 2), "mi_35m": (10, 8)}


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

        if name == "mi_35m":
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
        if name == "kurganets_25":
            assert bones["cabin"]["parent"] == "base"
            for i, suffix in enumerate(("R2", "L2", "R1", "L1")):
                assert bones[f"canister_{suffix}"]["parent"] == f"move_round{i}"
        print(f"OK {name}: {seats} seats, {missiles} missiles")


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
