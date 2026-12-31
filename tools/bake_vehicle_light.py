"""Bake flat vehicle paint from local occlusion and diffuse sky/ground lighting."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

from shade_vehicle_surfaces import ASSETS, BASELINE, FACE_NORMAL, PAINT, VEHICLES, free_strip, save
from tiltrotor_glass import map_window, paint_glass

EXTERIOR = {
    **VEHICLES,
    'v_22': set('fuselage cockpit flight_deck cargo_shell entry move_door_upper move_door_lower '
                'tail_boom empennage move_elevator move_ramp_lower move_ramp_upper wing'.split())
            | {f'{part}_{side}' for side in 'LR' for part in (
                'nose', 'fin', 'move_rudder', 'sponson', 'wing', 'move_flaperon_in', 'move_flaperon_out',
                'pylon', 'move_nacelle', 'move_bay_inner', 'move_bay_outer', 'move_nose_cover')},
    'mv_75a': set('Airframe Cabin_shell Flight_deck Chin_fairing Tailcone Main_wing'.split())
              | {f'{part}_{side}' for side in 'LR' for part in (
                  'Stabilizer', 'move_Ruddervator', 'Side_ports', 'move_Slide', 'move_Pilot', 'Stub_wing',
                  'Main_fairing', 'move_Flap', 'move_Aileron', 'Engine', 'move_Tilt', 'Intake')},
    'comanche_beast': VEHICLES['rah_66'],
    'kf51': set('base skirt_L skirt_R bow move_driver engine turret port_armor starboard_armor '
                'barrel gun_tube thermal_shroud passengerWeaponStationYaw passengerWeaponStationPitch '
                'move_launcher bay roof_shell panoramic roof_fittings move_hatch_commander move_hatch_gunner'.split()),
    'kurganets_25': VEHICLES['kurganets_25'] | set('move_rear_ramp move_roof_hatch move_driver_hatch '
                    'move_commander_hatch forward_sight panorama engine_screen barrel'.split())
                    | {f'{side}_armor_{index}' for side in ('left', 'right') for index in range(1, 8)},
}
MOVING = {'turret', 'barrel', 'passengerWeaponStationYaw', 'passengerWeaponStationPitch', 'panorama', 'panoramic'}


EXTERIOR['osprey_hawk'] = EXTERIOR['v_22'] | set(
    'Hawk_nose turret barrel Hawk_stub_L Hawk_stub_R refueling_probe nose_sensor cargo_bay '
    'wing_bearing mast_L mast_R main_well_L main_well_R nose_well move_cluster '
    'M299_L M299_R 9X_rail_L 9X_rail_R move_rotor_L move_rotor_R '
    'move_leg_L move_leg_R move_leg_N wheels_L wheels_R wheels_N'.split())
EXTERIOR['osprey_hawk'].update(f'{part}_{side}{index}' for part in ('blade', 'blade_root')
                               for side in 'LR' for index in range(1, 4))
HAWK_GREYS = {tuple(bytes.fromhex(code)): (value,) * 3 for code, value in {
    '7e95a9': 110, '738b9f': 101, '536b80': 79, '576670': 76, '8199ad': 115,
    '414e5c': 61, '344453': 53, '425d73': 69, '70879b': 98, '8f9ca2': 120,
    '53697d': 78, '536d84': 81, '253644': 43, '273342': 42,
    '5e788f': 88, '91a7b9': 125, '70899f': 100, '93a8b9': 126,
    '344c60': 56, '344755': 54,
    '61788d': 87, '677f94': 93, '435c70': 68, 'b1bfca': 169, '536e83': 80,
    '344048': 55, '52616d': 79, '101822': 22, '101623': 20, '202633': 35,
    '9eacb7': 155, '99aab6': 148, '556777': 83, '111d28': 25, '748798': 111,
    '304354': 52,
}.items()}


def transform(item):
    matrix = np.eye(4)
    for axis, angle in enumerate(np.radians(item.get('rotation', []))):
        first, second = (axis + 1) % 3, (axis + 2) % 3
        rotation = np.eye(3)
        rotation[first, first] = rotation[second, second] = np.cos(angle)
        rotation[first, second] = -np.sin(angle)
        rotation[second, first] = np.sin(angle)
        matrix[:3, :3] = rotation @ matrix[:3, :3]
    pivot = np.array(item.get('pivot', [0, 0, 0]))
    matrix[:3, 3] = pivot - matrix[:3, :3] @ pivot
    return matrix


def surfaces(bone, matrix, size):
    for box in bone.get('cubes', []):
        local = matrix @ transform(box)
        padding = box.get('inflate', 0)
        extent = np.array(box['size']) + 2 * padding
        for side, face in box['uv'].items():
            normal = np.array(FACE_NORMAL[side])
            axis = np.argmax(abs(normal))
            corners = np.zeros((4, 3))
            corners[:, axis] = (normal[axis] + 1) / 2
            corners[:, (axis + 1) % 3] = [0, 1, 1, 0]
            corners[:, (axis + 2) % 3] = [0, 0, 1, 1]
            points = box['origin'] + corners * extent - padding
            start = np.array(face['uv'])
            yield (points @ local[:3, :3].T + local[:3, 3], local[:3, :3] @ normal,
                   np.array([start, start + face['uv_size']]), face, None)
    mesh = bone.get('poly_mesh', {})
    for poly in mesh.get('polys', []):
        points = np.array([mesh['positions'][vertex[0]] for vertex in poly])
        points = points @ matrix[:3, :3].T + matrix[:3, 3]
        normal = np.cross(points, np.roll(points, -1, axis=0)).sum(axis=0)
        if np.linalg.norm(normal) < 1e-8:
            continue
        coords = np.array([mesh['uvs'][vertex[2]] for vertex in poly])
        coords[:, 1] = 1 - coords[:, 1]
        yield points, normal / np.linalg.norm(normal), coords * size, poly, mesh


def split_surface(points):
    if len(points) == 4:
        def diagonal(pair):
            ends = points[pair]
            return (np.linalg.norm(ends[1] - ends[0]), sorted(map(tuple, abs(ends))))

        if diagonal([1, 3]) < diagonal([0, 2]):
            points = np.roll(points, -1, axis=0)
    return [points[[0, index - 1, index]] for index in range(2, len(points))]


def blocker_distance(scene, origins, vectors, start, stop):
    distance = np.full(len(origins), 7.0)
    offset = np.zeros(len(origins), dtype='f')
    active = np.arange(len(origins))
    for _ in range(stop - start + 1):
        rays = vectors[active]
        hits = scene.run(origins[active] + offset[active, None] * rays, rays, output=1)
        own = (hits['primID'] >= start) & (hits['primID'] < stop)
        travel = offset[active] + hits['tfar']
        distance[active[~own]] = travel[~own]
        retry = own & (travel < 7)
        if not retry.any():
            break
        active = active[retry]
        offset[active] = travel[retry] + .001
    return distance


def lighting(triangles, targets):
    scene = EmbreeScene()
    TriangleMesh(scene, np.asarray(triangles, dtype=np.float32))
    heights = np.repeat((np.arange(12) + .5) / 6 - 1, 16)
    angles = np.tile(np.arange(16) * np.pi / 8, 12)
    radius = np.sqrt(1 - heights ** 2)
    directions = np.column_stack((radius * np.cos(angles), heights, radius * np.sin(angles)))
    for (start, stop), normal, *_ in targets:
        weights = directions @ normal
        valid = weights > 1e-6
        weights = weights[valid]
        rays = directions[valid]
        pieces = np.asarray(triangles[start:stop])
        areas = np.linalg.norm(np.cross(pieces[:, 1] - pieces[:, 0], pieces[:, 2] - pieces[:, 0]), axis=1)
        if not areas.any():
            yield 1.0
            continue
        samples = (.45 * pieces.mean(axis=1, keepdims=True) + .55 * pieces).reshape(-1, 3) + .015 * normal
        origins = np.repeat(samples, len(rays), axis=0).astype('f')
        vectors = np.tile(rays, (len(samples), 1)).astype('f')
        distance = blocker_distance(scene, origins, vectors, start, stop).reshape(len(samples), -1)
        occlusion = np.average(np.maximum(0, 1 - distance / 7), axis=0, weights=areas.repeat(3))
        sky = 1 + .115 * rays[:, 1]
        yield np.average(sky * (1 - .24 * occlusion), weights=weights)


def panel_lighting(triangles, faces):
    lights = list(lighting(triangles, faces))
    edges = defaultdict(list)
    neighbors = defaultdict(set)
    areas = {}
    for index, (_, normal, _, mesh, color, points) in enumerate(faces):
        if mesh is None:
            continue
        vector = np.cross(points, np.roll(points, -1, axis=0)).sum(axis=0)
        area = np.linalg.norm(vector) / 2
        if area < 1e-8 or np.max(abs((points - points[0]) @ normal)) > .001:
            continue
        areas[index] = area
        vertices = list(map(tuple, points.round(5)))
        for first, second in zip(vertices, vertices[1:] + vertices[:1]):
            if first == second:
                continue
            edge = (color, min(first, second), max(first, second))
            for other in edges[edge]:
                neighbors[index].add(other)
                neighbors[other].add(index)
            edges[edge].append(index)

    visited = set()
    for seed in neighbors:
        if seed in visited:
            continue
        normal = faces[seed][1]
        origin = faces[seed][-1][0]
        panel = [seed]
        visited.add(seed)
        for current in panel:
            for other in sorted(neighbors[current] - visited):
                if normal @ faces[other][1] < .999999:
                    continue
                if np.max(abs((faces[other][-1] - origin) @ normal)) > .001:
                    continue
                panel.append(other)
                visited.add(other)
        if len(panel) > 1:
            light = sum(lights[key] * areas[key] for key in panel) / sum(areas[key] for key in panel)
            for key in panel:
                lights[key] = light
    return lights


def remap(face, mesh, tile, size):
    if mesh is None:
        face.update(uv=(tile + 2).tolist(), uv_size=[4, 4])
        return
    repeated = face[-1] == face[-2]
    for index, vertex in enumerate(face):
        if repeated and index == len(face) - 1:
            vertex[2] = face[-2][2]
            break
        offset = ((2, 2), (6, 2), (6, 6), (2, 6))[index]
        horizontal, vertical = (tile + offset) / size
        vertex[2] = len(mesh['uvs'])
        mesh['uvs'].append([horizontal, 1 - vertical])


def fit_transport(model):
    """Apply the transport's Blockbench finishing pass after atlas allocation."""
    bones = model["bones"]
    by_name = {b["name"]: b for b in bones}
    # The port door glass must be drawn with its parent, before the lower door.
    glass = by_name["move_entry_glass"]
    bones.remove(glass)
    bones.insert(bones.index(by_name[glass["parent"]]) + 1, glass)
    # These duplicated jambs and cabin rails intersect the finished inner skins.
    # Keep them in the shading baseline so the UV tiles are allocated identically.
    for name, sizes in (
        ("cockpit", {(1.361702, 25.106383, 1.617021), (2.127659, 1.361702, 8.096289)}),
        ("cargo_shell", {(1.106383, .893617, 117.217931)}),
    ):
        cubes = by_name[name]["cubes"]
        kept = [c for c in cubes if tuple(c["size"]) not in sizes]
        if len(cubes) - len(kept) != 4:
            raise ValueError(f"MV-22 {name} changed. Review the door frames and cabin rails.")
        by_name[name]["cubes"] = kept

    # Match the fitted Bedrock mesh convention without touching face order.
    # Compact by value so unused pre-bake UVs never make it into the game.
    size = [model["description"]["texture_" + axis] for axis in ("width", "height")]
    for bone in bones:
        mesh = bone.get("poly_mesh")
        if not mesh:
            continue
        if not mesh["normalized_uvs"]:
            raise ValueError(f"Expected raw normalized UVs in {bone['name']}")
        for i, (key, scale) in enumerate((("positions", (1, 1, 1)), ("normals", (-1, -1, -1)), ("uvs", size))):
            indices = {}
            for face in mesh["polys"]:
                for vertex in face:
                    point = tuple(round(x * s, 6) for x, s in zip(mesh[key][vertex[i]], scale, strict=True))
                    vertex[i] = indices.setdefault(point, len(indices))
            mesh[key] = list(indices)
        mesh["normalized_uvs"] = False


def bake(name, source, output):
    geometry = f'models/bedrock/vehicle/{name}.geo.json'
    texture = f'textures/bedrock/vehicle/{name}.png'
    original = 'rah_66' if name == 'comanche_beast' else name
    document = json.loads((source / geometry.replace(name, original)).read_bytes())
    model = document['minecraft:geometry'][0]
    if name == 'comanche_beast':
        model['description']['identifier'] = 'geometry.comanche_beast'
    elif name == 'rah_66':
        parents = {bone['name']: bone.get('parent') for bone in model['bones']}

        def on_wing(key):
            while key:
                if key == '06_stub_wings':
                    return True
                key = parents[key]
            return False

        model['bones'] = [bone for bone in model['bones'] if not on_wing(bone['name'])]
    image = Image.open(source / texture.replace(name, original)).convert('RGBA')
    region = {'mi_35m': (392, 472, 32), 'rah_66': (512, 0, 512)}.get(original)
    if original in ('v_22', 'mv_75a', 'osprey_hawk'):
        region = (image.width - 34, image.height - 34, 32)
    if region:
        paint_glass(image, *region)
        corner = np.array(region[:2])
    size = np.array(image.size)
    if name == 'kf51':
        paint = {image.getpixel((16 + 32 * index, 16)) for index in range(8)}
    elif name == 'osprey_hawk':
        paint = {color + (255,) for color in HAWK_GREYS}
    else:
        paint = {tuple(bytes.fromhex(code)) + (255,) for code in PAINT[original].split()}
    bones = {bone['name']: bone for bone in model['bones']}
    if name == 'osprey_hawk':
        shell = bones['cargo_shell']
        skin = max(abs(point[0]) for point in shell['poly_mesh']['positions'])
        for box in shell['cubes']:
            width, height, length = box['size']
            left = box['origin'][0]
            if length > 110 and height < 1 and width > 1:
                if np.isclose(left, -skin):
                    box['origin'][0] += 0.125
                elif not np.isclose(left + width, skin):
                    continue
                box['size'][0] -= 0.125
    triangles = defaultdict(list)
    targets = defaultdict(list)
    patterned = set()
    for panel, bone in bones.items():
        if panel.startswith(('trackMov', 'wheel')) and panel not in EXTERIOR[name]:
            continue
        group = 'base'
        matrix = np.eye(4)
        ancestor = bone
        while ancestor:
            key = ancestor['name']
            if group == 'base' and (key in MOVING or key.startswith('move_')):
                group = key
            matrix = transform(ancestor) @ matrix
            ancestor = bones.get(ancestor.get('parent'))
        for points, normal, coords, face, mesh in surfaces(bone, matrix, size):
            window = region and np.all(coords >= corner - .001) and np.all(coords <= corner + region[2] + .001)
            if window:
                map_window(points, normal, face, mesh, size, region)
            if len(points) == 4 and np.array_equal(points[-1], points[-2]):
                points = points[:-1]
            start = len(triangles[group])
            triangles[group].extend(split_surface(points))
            if window or panel not in EXTERIOR[name]:
                continue
            low = np.floor(coords.min(axis=0)).astype(int)
            high = np.maximum(low + 1, np.ceil(coords.max(axis=0)).astype(int))
            colors = image.crop((*low, *high)).getcolors(1)
            if name == 'osprey_hawk' and not colors:
                patterned.add((*low, *high))
            if colors and colors[0][1] in paint:
                span = (start, len(triangles[group]))
                targets[group].append((span, normal, face, mesh, colors[0][1][:3], points))
    if patterned:
        palette = {(*rgb, 255): (*grey, 255) for rgb, grey in HAWK_GREYS.items()}
        for bounds in sorted(patterned):
            panel = image.crop(bounds)
            pixels = panel.get_flattened_data() if hasattr(panel, 'get_flattened_data') else panel.getdata()
            panel.putdata([palette.get(pixel, pixel) for pixel in pixels])
            image.paste(panel, bounds)
    changes = defaultdict(list)
    for group, faces in targets.items():
        for light, (_, _, face, mesh, color, _) in zip(panel_lighting(triangles[group], faces), faces, strict=True):
            level = round((light - 1) / .035) - int(group == 'turret')
            if name == 'osprey_hawk':
                color = HAWK_GREYS[color]
            if level or name == 'osprey_hawk':
                shaded = tuple(round(channel * (1 + .035 * level)) for channel in color)
                changes[shaded].append((face, mesh))
    if not changes:
        raise ValueError(f'No eligible surfaces: {name}')
    columns = 10
    start = np.array(free_strip(model, *size, columns * 8, ((len(changes) + columns - 1) // columns) * 8))
    for index, (color, faces) in enumerate(changes.items()):
        tile = start + np.array([index % columns, index // columns]) * 8
        image.paste((*color, 255), (*tile, *(tile + 8)))
        for face, mesh in faces:
            remap(face, mesh, tile, size)
    if name in ("v_22", "osprey_hawk"):
        from osprey_idws import build
        build(model["bones"], image)
    if name == "v_22":
        fit_transport(model)
    save(output / geometry, document)
    (output / texture).parent.mkdir(parents=True, exist_ok=True)
    image.save(output / texture)
    print(name, sum(map(len, changes.values())), 'faces,', len(changes), 'tiles,', len(targets), 'groups')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ASSETS)
    parser.add_argument('--vehicle', choices=EXTERIOR, action='append')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        for vehicle in args.vehicle or EXTERIOR:
            baseline = BASELINE
            if vehicle == 'kf51':
                baseline = Path(directory)
                (baseline / 'textures/bedrock/vehicle').mkdir(parents=True)
                runpy.run_path(str(Path(__file__).with_name('build_kf51.py')),
                               init_globals={'EXPORT_ROOT': baseline, 'UNSHADED': True})
            bake(vehicle, baseline, args.output)
