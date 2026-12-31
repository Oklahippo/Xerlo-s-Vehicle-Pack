"""Bind artist-selected parts to local firing pivots after model export."""
from pathlib import Path
import json


def layout(name, level):
    if name == "kf51":
        yield "main", "barrel", (), (), ("gun_tube", "thermal_shroud")
        yield "coax", "barrel", (6,7), (), ()
        yield "station", "passengerWeaponStationPitch", (3,4) if level<4 else (), (), ()
    elif name == "object_787":
        yield "station", "passengerWeaponStationPitch", (), range(30), ()
    elif name == "borsuk":
        yield "coax", "barrel", (), (), ()
        yield "main", "barrel", (1,2,3,4), (), ()
    elif name == "kurganets_25":
        yield "coax", "barrel", (6,7) if level==4 else (16,17), (), ()
        yield "main", "barrel", range(2,6) if level==4 else range(3,15), (), ()
    elif name == "mi_35m":
        yield "main", "barrel", (2,3) if level>=3 else range(5,11), (), ()
    elif name in ("rah_66","comanche_beast"):
        yield "main", "barrel", range(2 if level>=3 else 8), (), ()
    elif name == "m1e3":
        yield "coax", "barrel", (), (range(126,172) if level<3 else range(98,144) if level==3 else ()), ()
    elif name == "f_35b":
        muzzle_start = (126, 106, 75)[level] if level < 3 else 0
        muzzle_faces = 28 if level < 2 else 14 if level == 2 else 0
        yield "main", "gun_pod", (), range(muzzle_start, muzzle_start + muzzle_faces), ()


def muzzle(name, level, channel):
    if name == "borsuk" and channel == "coax":
        return [-4.7,41.5,-12.6], [.8,.8,10], [317,179]
    if name == "m1e3" and channel == "coax" and level == 4:
        return [-4,32.78,-40.1], [.8,.8,6.1], [388,77]
    if name == "kf51" and channel == "station" and level == 4:
        return [4.56,46.35,37.12], [.8,.74,2.1], [257,1]
    if name == "f_35b" and level >= 3:
        return [-.8,15.05,-.6], [1.6,1.6,3.5], [180,823]


def bind(doc, name, level, restore=False):
    bones = doc["minecraft:geometry"][0]["bones"]
    lookup = {bone["name"]:bone for bone in bones}
    changed = False
    bindings = list(layout(name, level))
    for channel, parent, cubes, polys, children in (reversed(bindings) if restore else bindings):
        key = "move_feed_"+channel
        if (key in lookup) != restore:
            continue
        base = lookup[parent]
        if restore:
            part = lookup[key]
            bones.remove(part)
        else:
            part = dict(name=key, parent=parent, pivot=[0,15.85,0] if name=="f_35b" else base["pivot"])
            extra = muzzle(name, level, channel)
            if extra:
                origin, size, uv = extra
                faces = {face:dict(uv=uv,uv_size=[1,1]) for face in ("north","east","west","up","down")}
                part["cubes"] = [dict(origin=origin,size=size,uv=faces)]
            bones.append(part)
        for child in children:
            lookup[child]["parent"] = parent if restore else key
        for field,indices in (("cubes",cubes),("polys",polys)):
            if not indices:
                continue
            source = base if field=="cubes" else base["poly_mesh"]
            if field=="polys" and not restore:
                part["poly_mesh"] = {key:value for key,value in source.items() if key!="polys"}
            target = part if field=="cubes" else part["poly_mesh"]
            if restore:
                for index,value in zip(indices,target[field],strict=True):
                    source[field].insert(index,value)
            else:
                target[field] = [source[field][index] for index in indices]
                source[field] = [value for index,value in enumerate(source[field]) if index not in indices]
        changed = True
    return changed


def finish(assets):
    for config in (assets/"sbw/vehicles").glob("*.json"):
        for level,model in enumerate(json.loads(config.read_bytes())["Models"]):
            path = assets/model["Model"][4:]
            doc = json.loads(path.read_bytes())
            if bind(doc,config.stem,level):
                path.write_bytes(json.dumps(doc,separators=(",",":")).encode())


if __name__ == "__main__":
    finish(Path(__file__).resolve().parents[1]/"src/main/resources/assets/xvp")
