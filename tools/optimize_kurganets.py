from __future__ import annotations

import argparse
import json
import re
import uuid
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BBMODEL = ROOT / "art/kurganets_25/kurganets25.bbmodel"
GEOJSON = ROOT / "src/main/resources/assets/xvp/models/bedrock/vehicle/kurganets_25.geo.json"
TEXTURE_SIZE = 512


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def collect_groups(nodes: list[object], result: dict[str, dict]) -> None:
    for node in nodes:
        if isinstance(node, str):
            continue
        name = node["name"]
        if name in result:
            raise ValueError(f"duplicate Blockbench group name: {name}")
        result[name] = node
        collect_groups(node.get("children", []), result)


def collect_referenced_ids(nodes: list[object], result: set[str]) -> None:
    for node in nodes:
        if isinstance(node, str):
            result.add(node)
        else:
            collect_referenced_ids(node.get("children", []), result)


def direct_entries(group: dict, elements: dict[str, dict]) -> list[tuple[str, dict]]:
    return [(item, elements[item]) for item in group.get("children", []) if isinstance(item, str)]


def keep_element(
    group_name: str,
    element: dict,
    name_ordinals: dict[tuple[str, str], int],
) -> bool:
    name = element["name"]
    key = (group_name, name)
    name_index = name_ordinals[key]
    name_ordinals[key] += 1

    if group_name in {"left_rear_grille", "right_rear_grille"} and name == "screen":
        return name_index % 2 == 0

    if group_name == "powerpack_mockup":
        if name == "cooling rib":
            return name_index % 3 != 1
        if name == "fin":
            return name_index % 2 == 0

    if group_name == "floor_pan" and name == "anti slip":
        return name_index % 2 == 0

    if re.fullmatch(r"(?:left|right)_rim_\d+", group_name) and name == "rim_bolt":
        return name_index % 2 == 0

    if group_name == "rear_ramp" and name in {"round cover", "pin"}:
        rotation = element.get("rotation", [0, 0, 0])
        return round(rotation[2]) % 90 == 0

    return True


def source_mesh_from_cubes(mesh_name: str, cubes: list[dict]) -> dict:
    mesh = {
        "name": mesh_name,
        "uuid": str(uuid.uuid4()),
        "visibility": True,
        "export": True,
        "autouv": 0,
        "type": "mesh",
        "origin": [0, 0, 0],
        "vertices": {},
        "faces": {},
    }
    face_corners = {
        "north": (0, 3, 2, 1),
        "south": (4, 5, 6, 7),
        "west": (0, 4, 7, 3),
        "east": (1, 2, 6, 5),
        "up": (3, 7, 6, 2),
        "down": (0, 1, 5, 4),
    }
    vertex_index = 0
    face_index = 0
    for cube in cubes:
        x0, y0, z0 = cube["from"]
        x1, y1, z1 = cube["to"]
        corners = [
            [x0, y0, z0],
            [x1, y0, z0],
            [x1, y1, z0],
            [x0, y1, z0],
            [x0, y0, z1],
            [x1, y0, z1],
            [x1, y1, z1],
            [x0, y1, z1],
        ]
        if any(round(value, 5) for value in cube.get("rotation", [0, 0, 0])):
            raise ValueError(f"cannot merge rotated cube {cube['name']}")
        for face_name, (a, b, c, d) in face_corners.items():
            face = cube["faces"].get(face_name)
            if not face or face.get("texture") is None:
                continue
            u0, v0, u1, v1 = face["uv"]
            uv_values = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            keys = []
            uv = {}
            for corner_index, uv_value in zip((a, b, c, d), uv_values):
                key = f"v{vertex_index:04d}"
                vertex_index += 1
                mesh["vertices"][key] = corners[corner_index]
                uv[key] = list(uv_value)
                keys.append(key)
            mesh["faces"][f"f{face_index:04d}"] = {
                "vertices": keys,
                "uv": uv,
                "texture": face.get("texture", 0),
            }
            face_index += 1
    return mesh


def runtime_mesh_from_cubes(cubes: list[dict]) -> dict:
    mesh = {
        "normalized_uvs": True,
        "positions": [],
        "normals": [],
        "uvs": [],
        "polys": [],
    }
    face_corners = {
        "north": ((0, 3, 2, 1), (0, 0, -1)),
        "south": ((4, 5, 6, 7), (0, 0, 1)),
        "west": ((0, 4, 7, 3), (-1, 0, 0)),
        "east": ((1, 2, 6, 5), (1, 0, 0)),
        "up": ((3, 7, 6, 2), (0, 1, 0)),
        "down": ((0, 1, 5, 4), (0, -1, 0)),
    }
    for cube in cubes:
        x0, y0, z0 = cube["origin"]
        sx, sy, sz = cube["size"]
        x1, y1, z1 = x0 + sx, y0 + sy, z0 + sz
        corners = [
            [x0, y0, z0],
            [x1, y0, z0],
            [x1, y1, z0],
            [x0, y1, z0],
            [x0, y0, z1],
            [x1, y0, z1],
            [x1, y1, z1],
            [x0, y1, z1],
        ]
        for face_name, (indices, normal) in face_corners.items():
            face = cube.get("uv", {}).get(face_name)
            if not face:
                continue
            u0, v0 = face["uv"]
            du, dv = face["uv_size"]
            uv_values = [(u0, v0), (u0 + du, v0), (u0 + du, v0 + dv), (u0, v0 + dv)]
            poly = []
            for corner_index, uv_value in zip(reversed(indices), reversed(uv_values)):
                x, y, z = corners[corner_index]
                position_index = len(mesh["positions"])
                mesh["positions"].append([x, y, z])
                normal_index = len(mesh["normals"])
                mesh["normals"].append(list(normal))
                uv_index = len(mesh["uvs"])
                mesh["uvs"].append([uv_value[0] / TEXTURE_SIZE, 1 - uv_value[1] / TEXTURE_SIZE])
                poly.append([position_index, normal_index, uv_index])
            mesh["polys"].append(poly)
    return mesh


def louvre_components(mesh: dict) -> list[list[int]]:
    faces = list(mesh["faces"].values())
    vertex_faces: dict[str, list[int]] = defaultdict(list)
    for face_index, face in enumerate(faces):
        for vertex in face["vertices"]:
            vertex_faces[vertex].append(face_index)
    adjacency: list[set[int]] = [set() for _ in faces]
    for linked_faces in vertex_faces.values():
        for face_index in linked_faces:
            adjacency[face_index].update(linked_faces)
    components: list[list[int]] = []
    seen: set[int] = set()
    for start in range(len(faces)):
        if start in seen:
            continue
        pending = [start]
        seen.add(start)
        component: list[int] = []
        while pending:
            current = pending.pop()
            component.append(current)
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    pending.append(neighbor)
        components.append(component)
    return components


def simplify_louvres(source_mesh: dict, runtime_mesh: dict) -> tuple[int, int]:
    source_faces = list(source_mesh["faces"].values())
    components = louvre_components(source_mesh)
    centers: list[tuple[int, float, float]] = []
    for component_index, component in enumerate(components):
        points = [
            source_mesh["vertices"][vertex]
            for face_index in component
            for vertex in source_faces[face_index]["vertices"]
        ]
        center = [sum(point[axis] for point in points) / len(points) for axis in range(3)]
        if center[1] > 32.75:
            region = 2
        elif min(point[0] for point in points) < -20:
            region = 0
        else:
            region = 1
        centers.append((component_index, center[2], region))

    keep_components: set[int] = set()
    for region in range(3):
        ordered = sorted((item for item in centers if item[2] == region), key=lambda item: item[1])
        keep_components.update(item[0] for item in ordered[::2])
    keep_faces = {
        face_index
        for component_index, component in enumerate(components)
        if component_index in keep_components
        for face_index in component
    }

    old_faces = list(source_mesh["faces"].items())
    vertex_map: dict[str, str] = {}
    new_vertices: dict[str, list[float]] = {}
    new_faces: dict[str, dict] = {}
    for face_index, (_, face) in enumerate(old_faces):
        if face_index not in keep_faces:
            continue
        new_face_vertices: list[str] = []
        new_uv: dict[str, list[float]] = {}
        for old_vertex in face["vertices"]:
            new_vertex = vertex_map.get(old_vertex)
            if new_vertex is None:
                new_vertex = f"v{len(vertex_map):04d}"
                vertex_map[old_vertex] = new_vertex
                new_vertices[new_vertex] = source_mesh["vertices"][old_vertex]
            new_face_vertices.append(new_vertex)
            new_uv[new_vertex] = face["uv"][old_vertex]
        new_faces[f"f{len(new_faces):04d}"] = {
            "vertices": new_face_vertices,
            "uv": new_uv,
            "texture": face.get("texture", 0),
        }
    source_mesh["name"] = "optimized_louvres"
    source_mesh["vertices"] = new_vertices
    source_mesh["faces"] = new_faces

    old_runtime = runtime_mesh
    new_runtime = {
        "normalized_uvs": old_runtime.get("normalized_uvs", True),
        "positions": [],
        "normals": [],
        "uvs": [],
        "polys": [],
    }
    position_map: dict[int, int] = {}
    normal_map: dict[int, int] = {}
    uv_map: dict[int, int] = {}
    for face_index, poly in enumerate(old_runtime["polys"]):
        if face_index not in keep_faces:
            continue
        new_poly: list[list[int]] = []
        for position_index, normal_index, uv_index in poly:
            new_position = position_map.get(position_index)
            if new_position is None:
                new_position = len(new_runtime["positions"])
                position_map[position_index] = new_position
                new_runtime["positions"].append(old_runtime["positions"][position_index])
            new_normal = normal_map.get(normal_index)
            if new_normal is None:
                new_normal = len(new_runtime["normals"])
                normal_map[normal_index] = new_normal
                new_runtime["normals"].append(old_runtime["normals"][normal_index])
            new_uv = uv_map.get(uv_index)
            if new_uv is None:
                new_uv = len(new_runtime["uvs"])
                uv_map[uv_index] = new_uv
                new_runtime["uvs"].append(old_runtime["uvs"][uv_index])
            new_poly.append([new_position, new_normal, new_uv])
        new_runtime["polys"].append(new_poly)
    runtime_mesh.clear()
    runtime_mesh.update(new_runtime)
    return len(old_faces), len(new_faces)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    bbmodel = load(BBMODEL)
    geo = load(GEOJSON)
    if bbmodel.get("xvp_optimization") or bbmodel.get("name") == "Kurganets-25 V10 Hybrid":
        print(json.dumps({"removed": 0, "merged_cubes": 0, "louvre_faces_before": 0, "louvre_faces_after": 0}, indent=2))
        return
    elements = {element["uuid"]: element for element in bbmodel["elements"]}
    groups: dict[str, dict] = {}
    collect_groups(bbmodel["outliner"], groups)
    bones = {bone["name"]: bone for bone in geo["minecraft:geometry"][0]["bones"]}
    targets = {
        "left_rear_grille": "left_rear_grille",
        "right_rear_grille": "right_rear_grille",
        "powerpack_mockup": "powerpack_mockup",
        "floor_pan": "floor_pan",
        "rear_ramp": "move_rear_ramp",
        **{
            f"{side}_rim_{index}": f"{side}_rim_{index}"
            for side in ("left", "right")
            for index in range(7)
        },
    }
    removed_by_group: dict[str, int] = defaultdict(int)
    removed_by_name: dict[str, int] = defaultdict(int)
    merged_by_group: dict[str, int] = defaultdict(int)
    louvre_faces_before = 0
    louvre_faces_after = 0
    name_ordinals: dict[tuple[str, str], int] = defaultdict(int)

    for source_name, runtime_name in sorted(targets.items()):
        group = groups[source_name]
        runtime_bone = bones.get(runtime_name)
        if runtime_bone is None:
            raise ValueError(f"runtime bone is missing: {runtime_name}")
        entries = direct_entries(group, elements)
        source_cubes = [(item, element) for item, element in entries if element.get("type") == "cube"]
        runtime_cubes = runtime_bone.get("cubes", [])
        if len(source_cubes) != len(runtime_cubes):
            raise ValueError(
                f"source/runtime order mismatch in {source_name}: "
                f"{len(source_cubes)} != {len(runtime_cubes)}"
            )

        kept_ids: list[str] = []
        kept_cubes: list[dict] = []
        screen_ids: list[str] = []
        screen_elements: list[dict] = []
        screen_runtime_cubes: list[dict] = []
        runtime_index = 0
        first_screen_position: int | None = None
        entry_by_id = dict(entries)
        for item in group.get("children", []):
            if not isinstance(item, str):
                kept_ids.append(item)
                continue
            element = entry_by_id[item]
            if element.get("type") != "cube":
                kept_ids.append(item)
                continue
            cube = runtime_cubes[runtime_index]
            runtime_index += 1
            if not keep_element(source_name, element, name_ordinals):
                removed_by_group[source_name] += 1
                removed_by_name[element["name"]] += 1
                continue
            if source_name in {"left_rear_grille", "right_rear_grille"} and element["name"] == "screen":
                if first_screen_position is None:
                    first_screen_position = len(kept_ids)
                screen_ids.append(item)
                screen_elements.append(element)
                screen_runtime_cubes.append(cube)
                continue
            kept_ids.append(item)
            kept_cubes.append(cube)

        if screen_elements:
            mesh = source_mesh_from_cubes("optimized_rear_screen", screen_elements)
            mesh_id = mesh["uuid"]
            elements[mesh_id] = mesh
            insert_at = first_screen_position if first_screen_position is not None else len(kept_ids)
            kept_ids.insert(insert_at, mesh_id)
            runtime_bone["poly_mesh"] = runtime_mesh_from_cubes(screen_runtime_cubes)
            merged_by_group[source_name] = len(screen_elements)
            for item in screen_ids:
                elements.pop(item, None)

        group["children"] = kept_ids
        runtime_bone["cubes"] = kept_cubes

    louvre = next((element for element in bbmodel["elements"] if element.get("name") == "original_louvres"), None)
    if louvre is not None:
        louvre_bone = bones.get("engine_screen")
        if louvre_bone is None or "poly_mesh" not in louvre_bone:
            raise ValueError("engine_screen runtime mesh is missing")
        louvre_faces_before, louvre_faces_after = simplify_louvres(louvre, louvre_bone["poly_mesh"])

    referenced_ids: set[str] = set()
    collect_referenced_ids(bbmodel["outliner"], referenced_ids)
    bbmodel["elements"] = [element for element in elements.values() if element["uuid"] in referenced_ids]

    result = {
        "removed": sum(removed_by_group.values()),
        "merged_cubes": sum(merged_by_group.values()),
        "by_group": removed_by_group,
        "by_name": removed_by_name,
        "merged_by_group": merged_by_group,
        "louvre_faces_before": louvre_faces_before,
        "louvre_faces_after": louvre_faces_after,
    }
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=dict))
        return

    bbmodel["name"] = "Kurganets-25 V10 Hybrid"
    save(BBMODEL, bbmodel)
    save(GEOJSON, geo)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=dict))


if __name__ == "__main__":
    main()
