"""Bake subtle panel shading into the optimized runtime palette."""
import json
from pathlib import Path

from PIL import Image

from bedrock_parts import save

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/xvp"
model_path = ASSETS / "models/bedrock/vehicle/kurganets_25.geo.json"
texture_path = ASSETS / "textures/bedrock/vehicle/kurganets_25.png"
model = json.loads(model_path.read_bytes())
atlas = Image.open(texture_path).convert("RGBA")
assert atlas.size == (512, 512)

tones = {
    40: ((96, 102, 80), {"turret", "left_skirt", "right_skirt", "move_rear_ramp"}),
    106: ((108, 114, 90), {"move_driver_hatch", "move_commander_hatch", "move_roof_hatch",
                         "move_rear_door", "forward_sight", "panorama", "upper_profile"}),
    142: ((91, 97, 76), {"gun_well", "rack_L", "rack_R", "cheek_L", "cheek_R",
                        "left_fender", "right_fender", "bow", "left_aft", "right_aft"}),
}
for start, (color, names) in tones.items():
    atlas.paste(color, (start - 1, 4, start + 25, 32))
    for bone in model["minecraft:geometry"][0]["bones"]:
        if bone["name"] not in names:
            continue
        for box in bone.get("cubes", []):
            for face in box["uv"].values():
                if face["uv"] in ([9, 9], [31, 25]):
                    face["uv"][0] += start - 9
        for point in bone.get("poly_mesh", {}).get("uvs", []):
            if 9 <= point[0] * 512 <= 27 and 9 <= (1 - point[1]) * 512 <= 27:
                point[0] += (start - 9) / 512

save(model_path, model)
atlas.save(texture_path)
