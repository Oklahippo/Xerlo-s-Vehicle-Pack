"""Sparse paired highlights for aircraft windows."""
import base64
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw


def paint_glass(image, left, top, size):
    tile = Image.new("RGBA", (size, size))
    positions = range((size // 2 - 1) % 12, size - 1, 12)
    for column in positions:
        for row in positions:
            tile.putpixel((column, row + 1), (255, 255, 255, 255))
            tile.putpixel((column + 1, row), (255, 255, 255, 255))
    image.paste(tile, (left, top))


def map_window(points, normal, face, mesh, atlas, region):
    left, top, size = region
    center = np.array([left, top]) + size / 2
    if mesh is None:
        width, height = np.linalg.norm(points[[3, 1]] - points[0], axis=1)
        extent = np.copysign([width, height], face['uv_size'])
        if max(width, height) > size - 1:
            raise ValueError('Window exceeds glass tile')
        face.update(uv=(center - extent / 2).tolist(), uv_size=extent.tolist())
        return
    if normal[np.argmax(abs(normal))] < 0:
        normal = -normal
    vertical = [0, 1, 0] if abs(normal[1]) < .9 else [0, 0, 1]
    across = np.cross(vertical, normal)
    across /= np.linalg.norm(across)
    local = points @ np.stack([across, np.cross(across, normal)], axis=1)
    middle = (local.max(axis=0) + local.min(axis=0)) / 2
    margin = (size - 1 - np.ptp(local, axis=0)) / 2
    if min(margin) < 0:
        raise ValueError('Window exceeds glass tile')
    offset = np.clip(middle - 12 * np.rint(middle / 12), -margin, margin)
    repeated = face[-1] == face[-2]
    for vertex, coords in zip(face, (local - middle + offset + center) / atlas, strict=True):
        if repeated and vertex is face[-1]:
            vertex[2] = face[-2][2]
            break
        vertex[2] = len(mesh['uvs'])
        mesh['uvs'].append([float(coords[0]), float(1 - coords[1])])


class Windows:
    def __init__(self, source):
        encoded = source["textures"][0]["source"].split(",", 1)[1]
        self.image = Image.open(BytesIO(base64.b64decode(encoded))).convert("RGBA")
        mask = Image.new("1", self.image.size)
        draw = ImageDraw.Draw(mask)
        for item in source["elements"]:
            for face in item["faces"].values():
                if face.get("texture") is None:
                    continue
                coords = face["uv"]
                if isinstance(coords, dict):
                    horizontal, vertical = zip(*coords.values())
                else:
                    horizontal, vertical = coords[::2], coords[1::2]
                draw.rectangle((min(horizontal) - 2, min(vertical) - 2,
                                max(horizontal) + 2, max(vertical) + 2), fill=1)
        self.left, self.top = next((left, top)
                                   for top in range(mask.height - 34, 1, -4)
                                   for left in range(mask.width - 34, 1, -4)
                                   if not mask.crop((left, top, left + 32, top + 32)).getbbox())
        paint_glass(self.image, self.left, self.top, 32)
        if (self.left, self.top) != (self.image.width - 34, self.image.height - 34):
            raise ValueError('Reserved aircraft glass tile is occupied')

    def map_mesh(self, item):
        vertices = item["vertices"]
        port = item["name"] == "port_glass__glass"
        roof = item["name"] in ("overhead__glass", "roof_edge__glass", "brow_glass")
        spans = [max(axis) - min(axis) for axis in zip(*vertices.values())]
        across_axis = 2 if port or (not roof and spans[2] > spans[0]) else 0
        down_axis = 2 if roof else 1
        points = {key: (point[across_axis], -point[down_axis]) for key, point in vertices.items()}
        horizontal, vertical = zip(*points.values())
        extent = max(spans[across_axis], spans[down_axis])
        width, height = (spans[2], spans[1]) if port else (extent, extent)
        size = 31.9 if port else 29
        middle = (min(horizontal) + max(horizontal)) / 2, (min(vertical) + max(vertical)) / 2
        for face in item["faces"].values():
            for key in face["vertices"]:
                across, down = points[key]
                face["uv"][key] = [
                    self.left + 16 + size * (across - middle[0]) / width,
                    self.top + 16 + size * (down - middle[1]) / height
                ]

    def map_side(self, part):
        side = "east" if part["origin"][0] < 0 else "west"
        part["uv"] = {side: dict(uv=[self.left, self.top], uv_size=[32, 32])}
