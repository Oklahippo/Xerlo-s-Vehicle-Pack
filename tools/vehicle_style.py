"""Final atlas pass for exported vehicle models and their distance variants."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
BLUE = "#163859"


def row(columns, top, width, height):
    return [(left, top, left + width, top + height) for left in columns]


LENSES = {
    "kurganets_25": [(476,396,500,420)],
    "zbd_100": [(1740,1740,1764,1764)],
    "kf51": [(4,476,24,496)],
    "m1e3": row([338,356],327,10,8) + row([198,214,230,438],346,4,4),
    "ly_1": [(218,2,222,6)],
    "f_35b": [(763,973,773,986)],
    "object_787": [(256,704,268,716),(1572,445,1600,473),(50,591,69,610)],
    "borsuk": [(361,250,369,258)],
    "rah_66": [(421,247,501,325)],
    "osprey_hawk": [(774,1802,870,1888)],
}
SCREENS = {
    "kurganets_25": row([4,52,100],354,44,26),
    "zbd_100": row([899,973],212,72,40) + row(range(535,615,20),256,18,32)
               + row([1831,1900,1969],1,67,42) + row(range(1667,1769,17),212,15,38),
    "kf51": row(range(0,504,126),351,122,76),
    "m1e3": row([154,272,390],54,112,54),
    "ly_1": [(809,956,894,997)],
    "f_35b": [(619,793,806,866)],
    "borsuk": [(175,386,335,442)] + row([175],446,56,30) + row([175],480,56,30),
    "mi_35m": row([67,95],2,24,24),
    "rah_66": row([169,253],329,32,28) + [(337,329,353,357)],
    "mv_75a": row([350,482],96,128,36) + row([722,838],2,112,62) + row([586,654],2,64,64),
    "v_22": row([1671,1769,1867,1965],835,36,38) + [(1721,880,1742,916)],
}
PARTS = {
    "object_787": "visor_lens glass TKN_glass aperture view_slit view_port eyecup",
    "mv_75a": "aperture glint",
    "mi_35m": "lens glint",
    "v_22": "lens__glass",
    "rah_66": "eo_aperture_0 eo_aperture_1 eo_aperture_2",
}


def display(width, height, mode):
    panel = Image.new("RGBA", (width,height), "#08191f")
    pen = ImageDraw.Draw(panel)
    cyan, amber = "#62dfc2", "#ffb958"
    mid, horizon = width//2, height//2
    radius = max(3, min(width,height)*3//8)
    step = max(4, radius//2)
    for column in range(mid % step,width,step):
        pen.line((column,0,column,height), "#16333b")
    for line in range(horizon % step,height,step):
        pen.line((0,line,width,line), "#16333b")
    if mode == 0:
        for size in (radius,radius//2):
            pen.ellipse((mid-size,horizon-size,mid+size,horizon+size),outline="#318f81")
        pen.line((mid,horizon,mid+radius//2,horizon-radius+1),cyan)
    elif mode == 1:
        pen.line([(0,height*0.7),(width*.3,height*.4),(width*.56,height*.65),(width*.8,height*.22),(width,height*.36)],cyan)
        pen.line([(0,height*.2),(width*.4,height*.24),(width*.67,height*.94)],"#277473")
    elif mode == 2:
        for index in range(-2,3):
            length = radius if not index else radius//2
            level = horizon+index*max(2,radius//3)
            pen.line((mid-length,level,mid+length,level),cyan)
    else:
        for index,percent in enumerate((.74,.43,.86,.6)):
            level = (index+1)*height//5
            pen.line((3,level,int(width*percent),level),cyan,max(1,height//14))
    pen.rectangle((mid-1,horizon-1,mid+1,horizon+1),fill=amber)
    pen.line((1,1,width//3,1),cyan)
    pen.line((width-4,1,width-2,1),amber)
    return panel


def named_tiles(name, image):
    if name not in PARTS:
        return
    source = next((ROOT/"art"/name).glob("*.bbmodel"))
    for part in json.loads(source.read_bytes())["elements"]:
        if part["name"] not in PARTS[name].split():
            continue
        for face in part["faces"].values():
            coords = face["uv"]
            if isinstance(coords,dict):
                horizontal,vertical = zip(*coords.values())
            else:
                horizontal,vertical = coords[::2],coords[1::2]
            rect = tuple(map(round,(min(horizontal),min(vertical),max(horizontal),max(vertical))))
            if rect[0]>=rect[2] or rect[1]>=rect[3]:
                continue
            tile = image.crop(rect)
            red,green,blue,alpha = max(tile.getcolors(65536),key=lambda pair:pair[0])[1]
            if alpha==255 and (name != "object_787" or blue > red+12):
                yield rect


def split_shared(name, assets):
    for path in (assets/"models/bedrock").glob("vehicle*/"+name+"*.geo.json"):
        doc = json.loads(path.read_bytes())
        changed = False
        for bone in doc["minecraft:geometry"][0]["bones"]:
            key = bone["name"]
            for cube in bone.get("cubes",[]):
                for side,face in cube["uv"].items():
                    left,top = [start+size/2 for start,size in zip(face["uv"],face["uv_size"])]
                    if name=="borsuk" and 252<=left<276 and 284<=top<308:
                        if key in ("foredeck","access","glazing","raised_window","inset_window"):
                            face.update(uv=[362,251],uv_size=[6,6])
                        elif key=="dash" and side in ("north","south"):
                            face.update(uv=[175,446],uv_size=[56,30])
                        else:
                            continue
                    elif name=="mi_35m" and key.startswith("cockpit_") and 382<=left<385 and 188<=top<191:
                        face.update(uv=[67+28*(cube["origin"][0]>bone["pivot"][0]),2],uv_size=[24,24])
                    else:
                        continue
                    changed = True
        if changed:
            path.write_bytes(json.dumps(doc,separators=(",",":")).encode())


def apply(name, assets=ASSETS):
    path = assets/f"textures/bedrock/vehicle/{name}.png"
    image = Image.open(path).convert("RGBA")
    family = {"comanche_beast":"rah_66"}.get(name,name)
    for rect in LENSES.get(family,[]) + list(named_tiles(family,image)):
        image.paste(BLUE,rect)
    for index,rect in enumerate(SCREENS.get("v_22" if name=="osprey_hawk" else family,[])):
        image.paste(display(rect[2]-rect[0],rect[3]-rect[1],index%4),rect)
    if name in ("mi_35m","borsuk"):
        split_shared(name, assets)
    image.save(path)


if __name__ == "__main__":
    for atlas in (ASSETS/"textures/bedrock/vehicle").glob("*.png"):
        apply(atlas.stem)
