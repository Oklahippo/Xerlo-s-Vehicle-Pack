"""Bake restrained directional armor shading into every XVP vehicle atlas."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from bedrock_parts import save

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/xvp"
BASELINE = ROOT / "art/shading_baseline"
VEHICLES = {
    "kurganets_25": {"base", "bow", "left_skirt", "right_skirt", "left_fender", "right_fender",
                     "left_nose", "right_nose", "left_aft", "right_aft", "upper_profile",
                     "forward_deck", "upper_trim", "bow_trim", "left_armor_1", "left_armor_2",
                     "right_armor_1", "right_armor_2", "gun_well", "cheek_L", "cheek_R", "pod_L",
                     "pod_R", "fairing_L", "fairing_R", "turret", "rack_L", "rack_R"},
    "borsuk": {"base", "left_apron", "right_apron", "left_wing", "right_wing", "centre", "back",
               "left_inset", "right_inset", "left_tail", "right_tail", "roof_transition", "left_edging",
               "right_edging", "left_nose", "right_nose", "left_rear", "right_rear", "foredeck",
               "crown_trim", "surface", "small_plates", "rear_shell", "roof_trim", "front_a", "front_b",
               "side_pod", "side_detail", "crew_roof", "power_bay", "skirting", "barrel"},
    "zbd_100": {"monocoque", "glacis", "skirts_L", "skirts_R", "upper_deck", "engine", "turret",
                "mantle", "barrel", "radar", "rear_bays", "vls", "cage_L", "cage_R", "sight", "array"},
    "mi_35m": {"aft_fairing", "tail", "fin", "hull", "powerplant", "exhaust_fairings", "nose_shell",
               "engine_front", "canopy_spandrel", "wing_L", "wing_R", "turret", "barrel", "wing_trim_port",
               "wing_trim_starboard"},
    "rah_66": {"01_longerons", "02_armour", "04_powerplant", "05_empennage", "06_stub_wings",
               "M261_L", "M261_R", "ATAS_L", "ATAS_R", "turret", "barrel"},
}
FACE_NORMAL = {"up": (0, 1, 0), "down": (0, -1, 0), "east": (1, 0, 0),
               "west": (-1, 0, 0), "north": (0, 0, -1), "south": (0, 0, 1)}


def free_strip(model, width, height, strip_width, strip_height):
    occupied = np.zeros((height, width), dtype=bool)

    def mark(x, y, w, h):
        x0, x1 = sorted((int(x), int(x + w)))
        y0, y1 = sorted((int(y), int(y + h)))
        occupied[max(0, y0):min(height, y1 + 1), max(0, x0):min(width, x1 + 1)] = True

    for bone in model["bones"]:
        for box in bone.get("cubes", []):
            for face in box["uv"].values():
                mark(*face["uv"], *face["uv_size"])
        mesh = bone.get("poly_mesh", {})
        for poly in mesh.get("polys", []):
            points = [mesh["uvs"][vertex[2]] for vertex in poly]
            mark(min(point[0] for point in points) * width,
                 (1 - max(point[1] for point in points)) * height,
                 (max(point[0] for point in points) - min(point[0] for point in points)) * width,
                 (max(point[1] for point in points) - min(point[1] for point in points)) * height)
    for y in range(height - strip_height - 1, -1, -1):
        for x in range(width - strip_width - 1, -1, -1):
            if not occupied[y:y + strip_height, x:x + strip_width].any():
                return x, y
    raise ValueError(f"No unoccupied {strip_width}x{strip_height} UV region")


PAINT = {
    'v_22': '7e95a9 738b9f 536b80',
    'osprey_hawk': '7e95a9 738b9f 536b80',
    'mv_75a': 'd5d8d4 cdd1ce acb4b6 a2abad',
    'kurganets_25': '666c55 606650 5b614c 6c725a 535b47 797f65',
    'borsuk': '838570 959782 71745f 565946',
    'zbd_100': 'dfc598 c4a77c 817460 626b37 93896f',
    'mi_35m': '526f80 526b7b 465f70 3c5363 638394 567384 4c697a 405767',
    'rah_66': '434240 494846 4a4947 454442 3d3d3c 35383b',
}


def bake(name, exterior):
    geometry = f'models/bedrock/vehicle/{name}.geo.json'
    texture = f'textures/bedrock/vehicle/{name}.png'
    document = json.loads((BASELINE / geometry).read_bytes())
    model = document['minecraft:geometry'][0]
    image = Image.open(BASELINE / texture).convert('RGBA')
    width, height = image.size
    paint = {tuple(bytes.fromhex(code)) + (255,) for code in PAINT[name].split()}
    tiles = {}
    left, top = free_strip(model, width, height, 80, 40)

    def tile(points, normal, panel):
        low = np.floor(np.min(points, axis=0)).astype(int)
        high = np.maximum(low + 1, np.ceil(np.max(points, axis=0)).astype(int))
        colors = image.crop((*low, *high)).getcolors(1)
        if not colors or colors[0][1] not in paint:
            return None
        lateral, upward, longitudinal = normal
        bias = {'turret': -2, 'upper_deck': 1, 'foredeck': 1, 'powerplant': 1,
                '04_powerplant': 1, 'rear_bays': -1, 'forward_deck': 1,
                '02_armour': -1, 'nose_shell': -1, 'roof_transition': -1}.get(panel, 0)
        tone = bias + round(2 * upward - 1.5 * abs(lateral) + longitudinal)
        if not tone:
            return None
        color = tuple(min(255, round(channel * (1 + .04 * tone))) for channel in colors[0][1][:3])
        if color not in tiles:
            row, column = divmod(len(tiles), 10)
            assert row < 5
            tiles[color] = left + column * 8, top + row * 8
        return tiles[color]

    count = 0
    for bone in model['bones']:
        panel = bone['name']
        if panel not in exterior:
            continue
        for box in bone.get('cubes', []):
            for side, face in box['uv'].items():
                origin = np.array(face['uv'])
                target = tile([origin, origin + face['uv_size']], FACE_NORMAL[side], panel)
                if target:
                    face.update(uv=[target[0]+2, target[1]+2], uv_size=[4, 4])
                    count += 1
        mesh = bone.get('poly_mesh', {})
        for poly in mesh.get('polys', []):
            points = [mesh['uvs'][vertex[2]] for vertex in poly]
            pixels = [(horizontal * width, (1 - vertical) * height) for horizontal, vertical in points]
            target = tile(pixels, mesh['normals'][poly[0][1]], panel)
            if target:
                repeated = poly[-1] == poly[-2]
                for vertex, (offset_x, offset_y) in zip(poly, ((2,2),(6,2),(6,6),(2,6))):
                    vertex[2] = len(mesh['uvs'])
                    mesh['uvs'].append([(target[0]+offset_x)/width, 1-(target[1]+offset_y)/height])
                if repeated:
                    poly[-1][2] = poly[-2][2]
                    mesh['uvs'].pop()
                count += 1
    for color, (horizontal, vertical) in tiles.items():
        image.paste((*color, 255), (horizontal, vertical, horizontal+8, vertical+8))
    assert count > 0
    save(ASSETS / geometry, document)
    image.save(ASSETS / texture)
    print(name, count, len(tiles))


if __name__ == '__main__':
    for vehicle, panels in VEHICLES.items():
        if vehicle != 'rah_66':
            bake(vehicle, panels)
