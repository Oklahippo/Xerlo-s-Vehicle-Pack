from __future__ import annotations

import argparse
import copy
import json
import math
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BBMODEL = ROOT / "art/kurganets_25/kurganets25.bbmodel"
GEOJSON = ROOT / "src/main/resources/assets/xvp/models/bedrock/vehicle/kurganets_25.geo.json"
TEXTURE_SIZE = 512
GROUP_TO_BONE = {"hull": "base", "upper": "turret"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def collect_parents(nodes: list[object], parents: dict[str, str]) -> None:
    for node in nodes:
        if isinstance(node, str):
            parents[node] = parents.get(node, "")
            continue
        for child in node.get("children", []):
            if isinstance(child, str):
                parents[child] = node["name"]
            else:
                collect_parents([child], parents)


def cross(a: list[float], b: list[float]) -> list[float]:
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def subtract(a: list[float], b: list[float]) -> list[float]:
    return [a[i] - b[i] for i in range(3)]


def dot(a: list[float], b: list[float]) -> float:
    return sum(a[i] * b[i] for i in range(3))


def normalized(value: list[float]) -> list[float] | None:
    length = math.sqrt(dot(value, value))
    return [component / length for component in value] if length > 1e-12 else None


def palette_cell(uv_points: list[list[float]]) -> tuple[int, int] | None:
    for row in range(2):
        for column in range(3):
            origin_u = 9 + 170 * column
            origin_v = 9 + 127 * row
            if all(
                -0.01 <= point[0] - origin_u <= 18.01
                and -0.01 <= point[1] - origin_v <= 18.01
                for point in uv_points
            ):
                return column, row
    return None


def polygon_boundary(first: list[object], second: list[object], shared_edge: frozenset[object]) -> list[object] | None:
    boundary_edges = []
    for vertices in (first, second):
        for start, end in zip(vertices, vertices[1:] + vertices[:1]):
            if frozenset((start, end)) != shared_edge:
                boundary_edges.append((start, end))
    if len(boundary_edges) != 4:
        return None
    result = [boundary_edges[0][0]]
    while len(result) < 4:
        next_vertex = next((end for start, end in boundary_edges if start == result[-1] and end not in result), None)
        if next_vertex is None:
            return None
        result.append(next_vertex)
    if not any(start == result[-1] and end == result[0] for start, end in boundary_edges):
        return None
    return result if len(set(result)) == 4 else None


def is_convex_quad(vertices: list[object], positions: dict[object, list[float]], normal: list[float]) -> bool:
    dropped_axis = max(range(3), key=lambda axis: abs(normal[axis]))
    axes = [axis for axis in range(3) if axis != dropped_axis]
    turns = []
    for index in range(4):
        first = subtract(positions[vertices[(index + 1) % 4]], positions[vertices[index]])
        second = subtract(positions[vertices[(index + 2) % 4]], positions[vertices[(index + 1) % 4]])
        turns.append(first[axes[0]] * second[axes[1]] - first[axes[1]] * second[axes[0]])
    epsilon = 1e-9
    return all(value >= -epsilon for value in turns) or all(value <= epsilon for value in turns)


def find_pairs(records: list[dict], positions: dict[object, list[float]]) -> dict[int, dict]:
    edges: dict[frozenset[object], list[tuple[int, object, object]]] = defaultdict(list)
    records_by_index = {record["index"]: record for record in records}
    for record in records:
        vertices = record["vertices"]
        for start, end in zip(vertices, vertices[1:] + vertices[:1]):
            edges[frozenset((start, end))].append((record["index"], start, end))

    candidates = []
    for edge, owners in edges.items():
        if len(owners) != 2:
            continue
        first_index, first_start, first_end = owners[0]
        second_index, second_start, second_end = owners[1]
        if first_start != second_end or first_end != second_start:
            continue
        first = records_by_index[first_index]
        second = records_by_index[second_index]
        if first["texture"] != second["texture"]:
            continue
        first_normal = first["normal"]
        second_normal = second["normal"]
        if first_normal is None or second_normal is None or dot(first_normal, second_normal) < 0.999999:
            continue
        first_shading_normal = first.get("shading_normal")
        second_shading_normal = second.get("shading_normal")
        if first_shading_normal is not None and second_shading_normal is not None:
            if dot(first_shading_normal, second_shading_normal) < 0.999999:
                continue
        if any(abs(dot(first_normal, subtract(positions[vertex], first["points"][0]))) > 1e-4 for vertex in second["vertices"]):
            continue
        exact_uv = all(first["uv_by_vertex"].get(vertex) == second["uv_by_vertex"].get(vertex) for vertex in edge)
        same_cell = first["palette"] is not None and first["palette"] == second["palette"]
        if not exact_uv and not same_cell:
            continue
        boundary = polygon_boundary(first["vertices"], second["vertices"], edge)
        if boundary is None or not is_convex_quad(boundary, positions, first_normal):
            continue
        edge_length = math.dist(positions[first_start], positions[first_end])
        candidates.append((-edge_length, min(first_index, second_index), max(first_index, second_index), boundary, same_cell))

    selected: dict[int, dict] = {}
    used: set[int] = set()
    for _, first_index, second_index, boundary, use_palette_uv in sorted(candidates):
        if first_index in used or second_index in used:
            continue
        first = records_by_index[first_index]
        second = records_by_index[second_index]
        selected[first_index] = {
            "second": second_index,
            "boundary": boundary,
            "use_palette_uv": use_palette_uv,
            "first": first,
            "second_record": second,
        }
        used.update((first_index, second_index))
    return selected


def optimize_source_mesh(mesh: dict) -> dict:
    old_faces = list(mesh["faces"].items())
    references_before = sum(len(face["vertices"]) for _, face in old_faces)
    triangles_before = sum(len(face["vertices"]) == 3 for _, face in old_faces)
    positions = mesh["vertices"]
    records = []
    for index, (_, face) in enumerate(old_faces):
        vertices = face["vertices"]
        if len(vertices) != 3:
            continue
        points = [positions[vertex] for vertex in vertices]
        normal = normalized(cross(subtract(points[1], points[0]), subtract(points[2], points[0])))
        uv_by_vertex = {vertex: face["uv"][vertex] for vertex in vertices}
        records.append({
            "index": index,
            "vertices": vertices,
            "points": points,
            "normal": normal,
            "uv_by_vertex": uv_by_vertex,
            "palette": palette_cell(list(uv_by_vertex.values())),
            "texture": face.get("texture"),
        })
    selected = find_pairs(records, positions)
    skipped = {pair["second"] for pair in selected.values()}
    new_faces = []
    for index, (_, face) in enumerate(old_faces):
        if index in skipped:
            continue
        pair = selected.get(index)
        if pair is None:
            new_faces.append(face)
            continue
        boundary = pair["boundary"]
        uv_by_vertex = {}
        if pair["use_palette_uv"]:
            uv = pair["first"]["uv_by_vertex"][pair["first"]["vertices"][0]]
            uv_by_vertex = {vertex: uv for vertex in boundary}
        else:
            for vertex in boundary:
                uv_by_vertex[vertex] = pair["first"]["uv_by_vertex"].get(vertex, pair["second_record"]["uv_by_vertex"].get(vertex))
        new_faces.append({"vertices": boundary, "uv": uv_by_vertex, "texture": face.get("texture", 0)})
    used_vertices = {vertex for face in new_faces for vertex in face["vertices"]}
    mesh["vertices"] = {key: value for key, value in positions.items() if key in used_vertices}
    mesh["faces"] = {f"f{index:04d}": face for index, face in enumerate(new_faces)}
    return {
        "faces_before": len(old_faces),
        "faces_after": len(new_faces),
        "triangle_faces_before": triangles_before,
        "triangle_equivalents_before": sum(max(0, len(face["vertices"]) - 2) for _, face in old_faces),
        "triangle_equivalents_after": sum(max(0, len(face["vertices"]) - 2) for face in new_faces),
        "vertex_references_before": references_before,
        "vertex_references_after": sum(len(face["vertices"]) for face in new_faces),
        "merged_pairs": len(selected),
    }


def runtime_uv(mesh: dict, corner: list[int]) -> list[float]:
    u, v = mesh["uvs"][corner[2]]
    return [u * TEXTURE_SIZE, (1 - v) * TEXTURE_SIZE]


def optimize_runtime_mesh(mesh: dict) -> dict:
    old_polys = mesh["polys"]
    references_before = sum(len(poly) for poly in old_polys)
    positions = {index: point for index, point in enumerate(mesh["positions"])}
    records = []
    triangle_count = 0
    for index, poly in enumerate(old_polys):
        if len(poly) == 3:
            corners = poly
        elif len(poly) == 4 and poly[2] == poly[3]:
            corners = poly[:3]
        else:
            continue
        triangle_count += 1
        vertices = [corner[0] for corner in corners]
        points = [positions[vertex] for vertex in vertices]
        normal = normalized(cross(subtract(points[1], points[0]), subtract(points[2], points[0])))
        uv_by_vertex = {corner[0]: runtime_uv(mesh, corner) for corner in corners}
        shading_normal = normalized(mesh["normals"][corners[0][1]])
        if shading_normal is None or any(
            normalized(mesh["normals"][corner[1]]) is None
            or dot(shading_normal, normalized(mesh["normals"][corner[1]])) < 0.999999
            for corner in corners
        ):
            continue
        palette = palette_cell(list(uv_by_vertex.values()))
        records.append({
            "index": index,
            "vertices": vertices,
            "corners_by_vertex": {corner[0]: corner for corner in corners},
            "points": points,
            "normal": normal,
            "shading_normal": shading_normal,
            "uv_by_vertex": uv_by_vertex,
            "palette": palette,
            "texture": 0,
        })
    selected = find_pairs(records, positions)
    skipped = {pair["second"] for pair in selected.values()}
    new_polys = []
    for index, poly in enumerate(old_polys):
        if index in skipped:
            continue
        pair = selected.get(index)
        if pair is None:
            new_polys.append(poly)
            continue
        first = pair["first"]
        second = pair["second_record"]
        normal_index = first["corners_by_vertex"][first["vertices"][0]][1]
        uv_index = first["corners_by_vertex"][first["vertices"][0]][2]
        corners = []
        for vertex in pair["boundary"]:
            if pair["use_palette_uv"]:
                corners.append([vertex, normal_index, uv_index])
            else:
                source_corner = first["corners_by_vertex"].get(vertex, second["corners_by_vertex"].get(vertex))
                corners.append([vertex, normal_index, source_corner[2]])
        new_polys.append(corners)
    mesh["polys"] = new_polys
    compact_runtime_attributes(mesh)
    return {
        "polys_before": len(old_polys),
        "polys_after": len(new_polys),
        "triangles_before": triangle_count,
        "triangle_equivalents_before": sum(1 if len(poly) == 4 and poly[2] == poly[3] else max(0, len(poly) - 2) for poly in old_polys),
        "triangle_equivalents_after": sum(1 if len(poly) == 4 and poly[2] == poly[3] else max(0, len(poly) - 2) for poly in new_polys),
        "corner_references_before": references_before,
        "corner_references_after": sum(len(poly) for poly in new_polys),
        "merged_pairs": len(selected),
        "attribute_counts_after": {name: len(mesh[name]) for name in ("positions", "normals", "uvs")},
    }


def compact_runtime_attributes(mesh: dict) -> None:
    for field, corner_index in (("positions", 0), ("normals", 1), ("uvs", 2)):
        old_values = mesh[field]
        remap: dict[int, int] = {}
        new_values = []
        for poly in mesh["polys"]:
            for corner in poly:
                old_index = corner[corner_index]
                if old_index not in remap:
                    remap[old_index] = len(new_values)
                    new_values.append(old_values[old_index])
                corner[corner_index] = remap[old_index]
        mesh[field] = new_values


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge safe coplanar Kurganets-25 triangle pairs.")
    parser.add_argument("--apply", action="store_true", help="Write the optimized Blockbench and runtime models.")
    args = parser.parse_args()

    bbmodel = load(BBMODEL)
    geo = load(GEOJSON)
    if not args.apply:
        bbmodel = copy.deepcopy(bbmodel)
        geo = copy.deepcopy(geo)
    parent_by_id: dict[str, str] = {}
    collect_parents(bbmodel["outliner"], parent_by_id)
    bones = {bone["name"]: bone for bone in geo["minecraft:geometry"][0]["bones"]}
    report = []
    for element in bbmodel["elements"]:
        if element.get("type") != "mesh" or not element.get("faces"):
            continue
        group = parent_by_id.get(element["uuid"], "")
        bone_name = GROUP_TO_BONE.get(group, group)
        bone = bones.get(bone_name)
        if bone is None or "poly_mesh" not in bone:
            continue
        source_result = optimize_source_mesh(element)
        runtime_result = optimize_runtime_mesh(bone["poly_mesh"])
        if source_result["merged_pairs"] or runtime_result["merged_pairs"]:
            report.append({"group": group, "mesh": element["name"], "source": source_result, "runtime": runtime_result})

    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "source_meshes_changed": len(report),
        "source_faces_merged": sum(item["source"]["merged_pairs"] for item in report),
        "runtime_face_pairs_merged": sum(item["runtime"]["merged_pairs"] for item in report),
        "details": report,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.apply:
        save(BBMODEL, bbmodel)
        save(GEOJSON, geo)


if __name__ == "__main__":
    main()
