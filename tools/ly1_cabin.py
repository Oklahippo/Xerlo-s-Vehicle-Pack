# SPDX-License-Identifier: GPL-3.0-only
"""Export the LY-1 crew compartment and single-surface XVP cab glazing."""
from math import cos, radians, sin

import numpy as np
from PIL import Image, ImageDraw

from tiltrotor_glass import paint_glass

REMOVED = {"stair_arms", "step_level", "step_well", "hatch_latch", "operations", "locker_bank"}
SWITCHES = [348, 488, 473, 501]
FACES = {
    ("seatback", "east"): [235, 193, 287, 253],
    ("rear_liner", "north"): [414, 121, 552, 169],
    ("overhead", "south"): SWITCHES,
    ("centre_stack", "south"): [365, 120, 413, 168],
    ("cluster", "south"): [74, 116, 218, 156],
    ("terminal", "south"): [809, 956, 894, 997],
    ("gear_grip", "up"): [69, 4, 73, 8],
    ("intercom", "east"): [81, 30, 143, 95],
    ("rail", "east"): SWITCHES,
    ("header", "east"): [294, 230, 473, 239],
}
SEATS = {"seat_01": (26.2, 8), "seat_02": (-8.6, -7)}


def prepare_truck(source):
    elements = {part["uuid"]: part for part in source["elements"]}
    groups = {g["uuid"]: g for g in source.get("groups", [])}
    nodes = {}

    def walk(node):
        group = groups.get(node["uuid"], node)
        name = group["name"]
        nodes[name] = node
        if name == "crew_hatch":
            group["origin"] = [-31.6, 26.1, 8.2]
        if name in ("column", "steering_wheel"):
            group["origin"][1] -= 1.05
        for child in node["children"]:
            if isinstance(child, dict):
                walk(child)
                continue
            part = elements[child]
            key = part["name"]
            # Keep the wipers against the header and clear the driver's forward sight line.
            if name in ("column", "steering_wheel") or key in ("cluster", "cluster_hood"):
                for prop in ("from", "to", "origin"):
                    if prop in part:
                        part[prop][1] -= 1.05
            if name == "cab" and key in ("arm", "wiper") or key == "visor_flap":
                for prop in ("from", "to", "origin"):
                    part[prop][1] += 1.08
                    if key != "visor_flap":
                        part[prop][2] += .9
            if part["type"] != "cube":
                continue
            for side, face in part["faces"].items():
                if (key, side) in FACES:
                    face["uv"] = FACES[key, side]
            if name in SEATS:
                old, new = SEATS[name]
                for prop in ("from", "to", "origin"):
                    x, y, z = part[prop]
                    part[prop] = [round(x - 13, 4), round(y - 5.6, 4), round((z - old) * .9 + new, 4)]
        if name in SEATS:
            group["origin"] = [-15.8, 15.2, SEATS[name][1]]

    for root in source["outliner"]:
        walk(root)
    nodes["crew_module"]["children"].extend(nodes[name] for name in SEATS)
    panel = next(uid for uid in nodes["service_L"]["children"] if uid in elements
                 and elements[uid]["name"] == "service_panel" and elements[uid]["from"][2] == -7.2)
    nodes["service_L"]["children"].remove(panel)
    elements[panel]["name"] = "door_panel"
    nodes["crew_hatch"]["children"] = [panel]
    nodes["entry_wall"]["children"] = [node for node in nodes["entry_wall"]["children"] if isinstance(node, dict)]
    for name in ("room_shell", "equipment"):
        nodes[name]["children"] = [uid for uid in nodes[name]["children"] if isinstance(uid, dict)
                                   or elements[uid]["name"] not in ("lower_bay", "port_wall", "floor_pan")]
    # Mount the mirrors on the moving forward door frames, clear of the glass.
    cab = nodes["cab"]["children"]
    for child in list(cab):
        if isinstance(child, dict):
            continue
        part = elements[child]
        if not part["name"].startswith("mirror"):
            continue
        cab.remove(child)
        door = "door_L" if part["from"][0] < 0 else "door_R"
        if part["name"] == "mirror_arm" and part["to"][2] - part["from"][2] > 3:
            part["to"][2] = -102
        for prop in ("from", "to", "origin"):
            part[prop][2] += 2.55
            part[prop][1] = round(34.2 + (part[prop][1] - 35) * .9, 4)
        nodes[door]["children"].append(child)


def side_window(part):
    points = {key: np.asarray(part["origin"]) + value for key, value in part["vertices"].items()}
    vertices = {key: value for key, value in part["vertices"].items() if abs(points[key][0]) > 29.9}
    faces = {key: value for key, value in part["faces"].items()
             if all(index in vertices for index in value["vertices"])}
    assert len(faces) == 4 and len(vertices) == 10
    return dict(part, vertices=vertices, faces=faces)


def cab_glass(parts, color):
    # One texel per model unit, including the slope of the two front panes.
    start = color.start + [2, 10]
    paint_glass(color.image, *start, 32)
    center = start + 16
    for pane in parts.b["move_pane_cab"]["cubes"]:
        extent = np.array([pane["size"][0], pane["size"][2]])
        pane["uv"] = {"up": dict(uv=(center + extent / 2).tolist(), uv_size=(-extent).tolist())}
    for side in "LR":
        mesh = parts.b["move_pane_door_" + side]["poly_mesh"]
        for face in mesh["polys"]:
            for point, _, uv in face:
                x, y, z = mesh["positions"][point]
                u, v = center + [(z + 94.8) * np.sign(x), 39.4 - y]
                mesh["uvs"][uv] = [u / 1024, 1 - v / 1024]


def instruments(image, atlas):
    with Image.open(atlas) as source:
        badge = source.crop((1784, 1784, 2040, 2040)).resize((224, 224), Image.Resampling.LANCZOS)
        image.paste(badge, (8, 792))
    draw = ImageDraw.Draw(image)
    draw.rectangle((74, 116, 217, 155), "#313736")
    for center, radius, angle in ((91, 12, 175), (126, 18, 143), (166, 18, 191), (201, 12, 335)):
        draw.ellipse((center-radius, 136-radius, center+radius, 136+radius), "#111615", "#646a63")
        for tick in range(13):
            theta = radians(140 + 22 * tick)
            draw.line([(center+cos(theta)*length, 136+sin(theta)*length)
                       for length in (radius-2, radius-5 if tick % 3 == 0 else radius-3)], "#e1dfc7")
        draw.line((center, 136, center+cos(radians(angle))*(radius-4),
                   136+sin(radians(angle))*(radius-4)), "#ed7644", 2)
        draw.rectangle((center-1, 135, center+1, 137), "#babcb0")
    for index, shade in enumerate(("#81542a", "#668759", "#823c32")):
        draw.rectangle((82+index*7, 119, 86+index*7, 121), shade)


def equipment_bays(parts, color, level, block):
    shell = parts.b["room_shell"]

    def panel(x0, x1, y0, y1, z0, z1, shade="3a4441"):
        block(shell, [(x0+x1)/2, (y0+y1)/2, (z0+z1)/2], [x1-x0, y1-y0, z1-z0], color(shade))
        return shell["cubes"][-1]

    panel(-31, -28.8, 9.2, 51, -36.8, 46.2)["uv"]["east"] = dict(uv=[460, 25], uv_size=[139, 70])
    panel(-28.8, 28.8, 13.6, 15, -36.8, 46.2, "303937")
    for y0, y1, z0, z1 in ((9.2, 51, -36.8, -6.9), (9.2, 51, 7.9, 46.2),
                           (9.2, 15, -6.9, 7.9), (37.7, 51, -6.9, 7.9)):
        wall = panel(28.8, 31, y0, y1, z0, z1)
        wall["uv"]["west"] = dict(uv=[599-(z0+36.8)*139/83, 25+(51-y1)*70/41.8],
                                   uv_size=[(z0-z1)*139/83, (y1-y0)*70/41.8])
    if level >= 3:
        return
    panel(6, 8.4, 15, 42, -15, 16)
    panel(8.4, 28.8, 40, 42, -15, 16)
    for low in (-16, 16):
        panel(8.4, 28.8, 15, 40, low, low+1)
    if level >= 2:
        return
    for depth in (-11.4, 12.4):
        panel(22.6, 28.8, 26, 27, depth-3.4, depth+3.4, "252c2c")
        panel(27.4, 28.8, 27, 32.8, depth-3.5, depth+3.5, "202625")
        monitor = panel(27.28, 27.4, 27.5, 32.4, depth-3.1, depth+3.1, "14191a")
        panel(23.5, 24.2, 27.32, 28.8, depth+1.8, depth+2.45, "262c31")
        panel(23.25, 24.4, 28.8, 29.3, depth+1.65, depth+2.6, "131719")
        monitor["uv"]["east"] = dict(uv=[809, 956], uv_size=[85, 41])
        panel(23, 26.8, 27, 27.32, depth-3, depth+3, "191e20")["uv"]["up"] = dict(
            uv=[348, 488], uv_size=[125, 13])
