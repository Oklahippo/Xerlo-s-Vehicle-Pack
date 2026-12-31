# SPDX-License-Identifier: GPL-3.0-only
"""F-35B export corrections for the hatches, inlet blend and centreline pod."""
from math import asin, atan2, ceil, cos, degrees, radians, sin, tau

import numpy as np

# Positive-X Blockbench hinge lines, measured at the middle of each door's thickness.
HINGES = {
    "nose_door": ((3.172, 29.615, -94.975), (3.841, 26.320, -57.643)),
    "vane_door": ((9.088, 26.728, -57.6), (9.088, 25.448, -28.8)),
}


def hinge(name):
    pair = HINGES.get(name[:-2])
    if pair is not None:
        return np.array(pair) * [-1 if name.endswith("_L") else 1, 1, 1]


def hinge_frames(bone, frames):
    """Convert a scalar door angle to the ZYX rotations used by VehicleMotion."""
    line = hinge(bone)
    if line is None:
        return frames
    axis = line[1] - line[0]
    axis /= np.linalg.norm(axis)
    x, y, z = axis
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])

    def angles(t, a):
        a = radians(a)
        matrix = np.eye(3) + sin(a) * skew + (1 - cos(a)) * (skew @ skew)
        xyz = [atan2(matrix[2, 1], matrix[2, 2]), asin(-matrix[2, 0]), atan2(matrix[1, 0], matrix[0, 0])]
        return [round(t, 7)] + [round(degrees(value), 6) for value in xyz]

    # Subdivide large arcs so linear interpolation does not pull the ends off the sill.
    result = [angles(frames[0][0], frames[0][-1])]
    for (t0, _, _, a0), (t1, _, _, a1) in zip(frames, frames[1:]):
        steps = max(1, ceil(abs(a1 - a0) / 6))
        result.extend(angles(t0 + (t1 - t0) * i / steps, a0 + (a1 - a0) * i / steps)
                      for i in range(1, steps + 1))
    return result


def fair_shoulders(source):
    """Blend the canopy's trailing rail into the inlet shoulders without a transverse step."""
    # A shared point may belong to the fixed deck, moving canopy or intake. Move every copy together.
    controls = (
        ((6.239, 58.288, -57.6), (5.45, 58.288, -57.6)),
        ((6.979, 57.901, -56.642), (5.56, 58.025, -56.642)),
        ((9.739, 55.373, -53.792), (9.9965, 53.2955, -53.792)),
        ((16.781, 45.346, -53.488), (16.2755, 43.4037, -53.488)),
        ((16.811, 45.469, -50.565), (16.86, 44.2, -50.565)),
        ((15.339, 44.446, -49.744), (15.51, 43.34, -49.744)),
        ((9.088, 25.824, -45.76), (9.088, 25.96978, -45.76)),
    )
    for part in source["elements"]:
        if part["type"] != "mesh" or abs(part["origin"][2] + 54) > 40:
            continue
        for key, vertex in part["vertices"].items():
            p = np.array(vertex) + part["origin"]
            if p[1] < 25 or p[2] < -58 or p[2] > -49:
                continue
            for before, after in controls:
                if abs(abs(p[0]) - before[0]) < .002 and abs(p[1] - before[1]) < .002 and abs(p[2] - before[2]) < .002:
                    target = np.array(after) * [np.sign(p[0]), 1, 1]
                    part["vertices"][key] = (target - part["origin"]).round(6).tolist()
                    break


def blend_shoulders(geometry, part, offset):
    # Average the normals only across the tangent shoulder skins. Keep the sharp
    # intake edge, canopy boundary and access-panel reveals independent.
    name = part["name"]
    if not name.startswith(("collar_", "flank_", "jaw_", "flush_rim_", "canopy_rear_")):
        return
    sign = -1 if name.endswith("_R") else 1
    for poly in geometry["polys"][offset:]:
        face_normal = geometry["normals"][poly[0][1]]
        if face_normal[1] <= .18:
            continue
        for corner in poly:
            x, y, z = geometry["positions"][corner[0]]
            x = abs(x)
            if z < -69 or z > -31.55 or y < 41:
                continue
            # The side of the cockpit rolls out into the broad upper surface of the inlet.
            aft = min(1., max(0., (z + 68.8) / 17.45))
            crown = min(1., max(0., (x - 4) / 4.6))
            deck = min(1., max(0., (x - 9) / 8))
            t = .85*crown - .31*deck*aft
            normal = np.array([sign*t, 1-.46*t, -.1-.11*aft+.23*max(0., (z+51)/20)])
            weight = min(1., max(0., (z + 69) / 10)) * min(1., max(0., (-z - 31.55) / 16))
            normal = normal * weight + np.asarray(face_normal) * (1-weight)
            normal = (normal / np.linalg.norm(normal)).round(6).tolist()
            corner[1] = len(geometry["normals"])
            geometry["normals"].append(normal)


def prepare_jet(source):
    fair_shoulders(source)

    def xyz(part):
        return np.asarray(list(part["vertices"].values())) + part["origin"]

    def change(part, i, point):
        vert = list(part["vertices"])[i]
        part["vertices"][vert] = (np.asarray(point) - part["origin"]).round(6).tolist()

    items = {p["name"]: p for p in source["elements"]}
    # The original interior caps protrude through the outside wall immediately aft of the roundel.
    for side, sign in (("R", 1), ("L", -1)):
        lower = items["lower_cheek_" + side]
        lower["faces"] = dict(list(lower["faces"].items())[:2])
        keep = {k for face in lower["faces"].values() for k in face["vertices"]}
        lower["vertices"] = {k: v for k, v in lower["vertices"].items() if k in keep}
        cheek = items["cheek_" + side]
        for i, (x, y, z) in enumerate(xyz(cheek)):
            if abs(z + 57.858) < .01:
                change(cheek, i, [sign * 9.088, 26.496, -57.6])
        # Weld the jog in the outer intake wall to the straight lip.
        wall = items["inlet_side_" + side]
        lip = xyz(items["DSI_lip_" + side])
        top, bottom = lip[[4, 6] if sign > 0 else [5, 7]]
        change(wall, 0 if sign > 0 else 3, top * .16 + bottom * .84)

    # Make the nose leaves straight along their common hinge and follow them with the cheek skin.
    for part in source["elements"]:
        if part["name"] not in ("cheek_R", "cheek_L", "nose_leaf"):
            continue
        start, end = HINGES["nose_door"]
        for i, (x, y, z) in enumerate(xyz(part)):
            if not 3.3 < abs(x) < 3.75 or not -90 < z < -61:
                continue
            u = (z - start[2]) / (end[2] - start[2])
            hx, hy, _ = np.array(start) * (1 - u) + np.array(end) * u
            top = y > (27.9 if z < -75 else 27.4)
            change(part, i, [np.sign(x) * hx, hy + (.224 if top else -.224), z])
    return {key: xyz(items[key]).round(6).tolist() for key in
            ("DSI_lip_R", "inlet_duct_R", "lower_cheek_R", "inlet_under_R", "cheek_R", "nose_leaf")}


def surface(parts, name, points, tile, outward):
    a, b, c = np.asarray(points[:3])
    if np.dot(np.cross(b - a, c - a), outward) < 0:
        points = points[::-1]
    parts.face(name, points, tile)


def airframe(parts, color, level, original):
    if level == 4:
        return
    for sign in (1, -1):
        def patch(points, paint, outward, bone="forebody"):
            mirrored = [[sign * x, y, z] for x, y, z in points]
            surface(parts, bone, mirrored, color(paint), [sign * outward[0], *outward[1:]])

        lip = original["DSI_lip_R"]
        duct = original["inlet_duct_R"]
        lower = original["lower_cheek_R"]
        floor = original["inlet_under_R"]
        patch([lower[3], lower[2], floor[2]], "54606e", (0, -1, 0))
        patch([lip[1], lip[0], lip[11], lip[10]], "495564", (1, 0, -1))
        patch([duct[3], duct[2], duct[11], duct[10]], "202630", (1, 0, 0))
        patch([duct[2], duct[1], duct[9], duct[11]], "171d25", (0, 0, -1))
        patch([duct[1], duct[5], duct[7], duct[9]], "171d25", (0, 0, -1))
        # Form a continuous inside wall between the moving sill and the fixed well.
        for name, (a, b) in HINGES.items():
            height = 33 if name == "nose_door" else 30.2
            patch([a, b, [b[0], height, b[2]], [a[0], height, a[2]]],
                  "495564", (-1, 0, 0))
            gap = .224 if name == "nose_door" else .232
            # Close both sides of the hinge with a return flange. Its edge sits on
            # the lower cheek even while the door leaves rotate out of the way.
            inside = [[x-.26, y+.15, z] for x, y, z in (a, b)]
            outside = [[x, y-gap, z] for x, y, z in (a, b)]
            patch([outside[0], outside[1], inside[1], inside[0]], "495564", (0, -1, 0))
            patch([outside[0], outside[1], b, a], "495564", (1, 0, 0))
    for z, width, low, high, nz in ((-94.975, 3.18, 29.36, 33.1, 1), (-57.63, 3.86, 26.05, 33.1, -1),
                                    (-57.6, 9.1, 26.48, 29.5, 1), (-28.8, 9.1, 25.21, 29.51, -1)):
        surface(parts, "forebody", [[-width, low, z], [width, low, z], [width, high, z],
                                    [-width, high, z]], color("495564"), [0, 0, nz])



def cylinder(parts, key, start, end, radius, tile, sides=6, end_tile=None):
    """Small polygonal tubes with a common end ring, in exported model space."""
    start, end = np.asarray(start), np.asarray(end)
    direction = end - start
    direction = direction / np.linalg.norm(direction)
    lateral = np.cross(direction, [1, 0, 0] if abs(direction[0]) < .9 else [0, 1, 0])
    lateral /= np.linalg.norm(lateral)
    up = np.cross(direction, lateral)
    rings = [[(p + radius * (lateral * cos(tau*i/sides) + up * sin(tau*i/sides))).round(5).tolist()
              for i in range(sides)] for p in (start, end)]
    parts.loft(key, rings, tile, end_tile.tolist() if end_tile is not None else None)


def nose_gear(parts, color, level, block):
    key = "move_nose_strut"
    parts.omit(key)
    bone = parts.b[key]
    # Keep the wheel centred between the fork arms both on the ground and in the well.
    bone["pivot"] = [0, 33.2, -61.5]
    wheel = parts.b["move_nose_wheel"]
    dz = -62.575 - wheel["pivot"][2]
    wheel["pivot"][2] = -62.575
    for item in wheel.get("cubes", []):
        for field in ("origin", "pivot"):
            if field in item:
                item[field][2] = round(item[field][2] + dz, 6)
    for point in wheel["poly_mesh"]["positions"]:
        point[2] = round(point[2] + dz, 6)
    if level == 4:
        return
    light, dark, steel = color("cfd5d8"), color("566272"), color("aeb9c3")
    sides = 6 if level < 2 else 4

    def tube(a, b, r, paint=light):
        cylinder(parts, key, a, b, r, paint, sides)

    tube([0, 33.2, -61.5], [0, 17.35, -62.7], 1.08)
    tube([0, 17.6, -62.68], [0, 10.06, -63.25], .72, steel)
    block(bone, [0, 10.25, -63.2], [4.24, 1.25, 1.68], light)
    for sign in (-1, 1):
        x = 1.94 * sign
        tube([x, 10.26, -63.21], [x, 4.576, -62.575], .49)
        if level <= 1:
            tube([x, 4.576, -62.575], [sign * 2.58, 4.576, -62.575], .65, steel)
    if level <= 2:
        tube([0, 18.48, -62.6], [0, 17.22, -62.7], 1.31, dark)
        tube([0, 19.4, -62.54], [0, 18.5, -62.6], 1.21)
        tube([0, 20.7, -62.5], [0, 29.4, -68.5], .49, steel)
        block(bone, [0, 22.65, -63.64], [2.16, 2.34, 1.58], dark)
        cylinder(parts, key, [0, 22.65, -64.34], [0, 22.65, -64.73], .97,
                 steel, 8, color("fffad9"))
    if not level:
        tube([0, 17.6, -61.84], [0, 13.69, -59.65], .38, dark)
        tube([0, 13.69, -59.65], [0, 10.24, -62.75], .42, steel)
        tube([-.75, 13.69, -59.65], [.75, 13.69, -59.65], .48)
        block(bone, [1.32, 20.65, -62.97], [1, 1.38, 1.4], steel)
        tube([-.87, 25, -62.42], [-1.34, 16.67, -62.32], .19, dark)
        tube([-1.34, 16.67, -62.32], [-1.94, 10.43, -62.79], .19, dark)
        tube([-1.94, 10.43, -62.79], [-2.27, 5.25, -62.36], .17, dark)


def hatch_details(parts, color, level, block):
    # Inner face of the fan door. The marking rotates with the door and is hidden in cruise.
    cover = parts.b["move_lift_door"]
    if level < 2:
        block(cover, [0, 55.96, -45.88], [7.87, .2, 4.16], color("cfd5d8"))
        tile = color.start + [2, 18]
        x, y = map(int, tile)
        for stripe in range(13):
            shade = (151, 41, 43, 255) if stripe % 2 == 0 else (231, 230, 215, 255)
            color.image.paste(shade, (x, y+2*stripe, x+50, y+2*stripe+2))
        color.image.paste((43, 62, 86, 255), (x, y, x+20, y+14))
        for row in range(9):
            for column in range(6 - row % 2):
                color.image.putpixel((x+int(1.5+column*3.25+1.6*(row % 2)), y+1+round(row*1.4)),
                                     (212, 220, 224, 255))
        cover["cubes"][-1]["uv"]["down"] = dict(uv=[x, y], uv_size=[50, 26])
    # The rim and side braces occupy the inside faces of the front wheel well.
    if not level:
        for sign in (1, -1):
            for z in (-90.6, -81, -71.1, -59.55):
                block(parts.b["forebody"], [sign*3.47, 31.85, z], [.4, 4.5, .54], color("aeb9c3"))
            cylinder(parts, "move_nose_strut", [sign*1.12, 22.12, -62.7],
                     [sign*1.89, 30.8, -67.8], .37, color("aeb9c3"), 5)
            cylinder(parts, "move_nose_strut", [sign*1.74, 24.46, -64.14],
                     [sign*1.88, 25.06, -61.67], .32, color("566272"), 5)


def gun_pod(parts, color, level, block):
    """Separate the keel attachment, swept inlet face and rounded lower shell."""
    key = "gun_pod"
    base = parts.b[key]
    # Leave space for the two internal doors down to their lowest point.
    stations = [(-14.8, .32, 24.94, 25.48), (-10.7, .73, 24.14, 25.45),
                (-6.5, 1.04, 22.48, 25.45), (-3.3, 1.18, 20.02, 25.46),
                (-.8, 1.22, 17.93, 25.49), (2.6, 1.27, 16.46, 25.51),
                (11, 1.31, 16.1, 25.62), (30, 1.26, 16.1, 25.89),
                (39, 1.14, 16.1, 26.21), (44.6, 1.01, 16.2, 26.55),
                (47.1, .89, 16.62, 26.88), (49.4, .76, 18.21, 27.17),
                (51.5, .6, 21.92, 27.43), (54, .47, 25.02, 27.7), (57.6, .25, 27.29, 28.02)]
    curves = [(1.1, 1.55, 14.54, 17.16), (4.8, 3.06, 12.98, 18),
              (10.8, 4.19, 11.74, 18.8), (18, 4.85, 11.05, 19.32),
              (25, 5, 10.91, 19.55), (32, 4.82, 11.18, 19.34),
              (39, 4.1, 12.07, 18.94), (45, 2.87, 13.37, 18.12),
              (48, 1.65, 14.45, 17.25), (49.55, .58, 15.38, 16.46)]
    profile_indices = ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14),
                       (0, 2, 3, 4, 5, 7, 9, 10, 11, 12, 14),
                       (0, 2, 4, 5, 7, 9, 11, 14), (0, 2, 5, 9, 11, 14), (0, 5, 9, 14))
    stations = [stations[index] for index in profile_indices[level]]
    if level >= 3:
        for profile in (stations, curves[::3]):
            parts.body(key, [(z, 0, width, low, high) for z, width, low, high in profile], color("515c6d"))
        return
    for sign in (-1, 1):
        for a, b in zip(stations, stations[1:]):
            for (f0, s0), (f1, s1), shade in (((0, .88), (.92, 1), "5b6674"),
                                             ((.92, 1), (1, 1.22), "4a5668")):
                points = [[sign*w*s, lo+(hi-lo)*f, z] for (z, w, lo, hi), f, s in
                          ((a, f0, s0), (a, f1, s1), (b, f1, s1), (b, f0, s0))]
                surface(parts, key, points, color(shade), [sign, 0, 0])
    for a, b in zip(stations, stations[1:]):
        surface(parts, key, [[sign*w*.88, lo, z] for (z, w, lo, hi), sign in
                             ((a, 1), (b, 1), (b, -1), (a, -1))], color("515c6d"), [0, -1, 0])
    for (z, w, lo, hi), s in ((stations[0], -1), (stations[-1], 1)):
        surface(parts, key, [[-w*1.22, hi, z], [w*1.22, hi, z], [w*.88, lo, z], [-w*.88, lo, z]],
                color("414d60"), [0, 0, s])

    # Cross sections of the lower gun blister. The widest part sits below the door sweep.
    indices = (0, 2, 4, 6, 9) if level == 2 else (0, 1, 2, 4, 6, 7, 9)
    curves = [curves[index] for index in indices]
    section = [(-.41, 0), (.41, 0), (1, .29), (1, .71),
               (.41, 1), (-.41, 1), (-1, .71), (-1, .29)]
    rings = [[[round(x*w, 4), round(lo+(hi-lo)*y, 4), z] for x, y in section] for z, w, lo, hi in curves]
    for first, second in zip(rings, rings[1:]):
        for i in range(len(section)):
            shade = "495564" if i in (0, 1, 2) else "566272" if i in (4, 5, 6) else "515c6d"
            parts.face(key, [first[i-1], first[i], second[i], second[i-1]], color(shade))
    for ring in (rings[0][::-1], rings[-1]):
        for index in (1, 3, 5):
            parts.face(key, [ring[0], *ring[index:index+3]], color("414d60"))
    # Place the dark mouth just below the front ramp. Its centre is also the in-game shot origin.
    cylinder(parts, key, [0, 15.85, 2.9], [0, 15.85, -.6], 1.28,
             color("414d60"), 6, color("222933"))
    if level < 2:
        cylinder(parts, key, [0, 15.85, -.57], [0, 15.85, -.72], .78,
                 color("36424c"), 6, color("171d25"))
