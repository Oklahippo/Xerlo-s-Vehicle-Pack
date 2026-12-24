"""Install the retractable belly station on the two baked Osprey variants."""
import json
import math
from pathlib import Path

from PIL import Image
from bedrock_parts import mesh


ROOT = Path(__file__).resolve().parents[1] / "src/main/resources"
GUN_OFFSET = 4.25
PALETTE = {
    "shell": (120, 128, 133), "edge": (79, 85, 91), "dark": (31, 35, 39),
    "metal": (54, 58, 61), "light": (167, 171, 173), "lens": (19, 45, 64),
    "key": (75, 123, 130), "brass": (150, 123, 72),
}


def build(bones, texture):
    bones[:] = [bone for bone in bones if not bone["name"].startswith("move_idws")]
    pixels = texture.convert("RGBA")
    samples = {}
    for vertical in range(2, pixels.height - 2, 5):
        for lateral in range(2, pixels.width - 2, 5):
            color = pixels.getpixel((lateral, vertical))
            if color[3] == 255 and color not in samples and all(
                pixels.getpixel((lateral + dx, vertical + dy)) == color
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ):
                samples[color] = [lateral, vertical]
    swatches = {key: samples[min(samples, key=lambda color: sum(
        (channel - target) ** 2 for channel, target in zip(color, rgb)))]
        for key, rgb in PALETTE.items()}

    def group(name, pivot, parent="root"):
        part = dict(name="move_idws_" + name, parent=parent if parent == "root" else parent["name"],
                    pivot=pivot, cubes=[])
        bones.append(part)
        return part

    def box(part, center, size, material, rotation=None):
        cube = dict(origin=[round(pos - span / 2, 4) for pos, span in zip(center, size)], size=size,
                    uv={face: dict(uv=swatches[material], uv_size=[1, 1])
                        for face in ("north", "south", "east", "west", "up", "down")})
        if rotation:
            cube.update(pivot=center, rotation=rotation)
        part["cubes"].append(cube)

    def hex_tube(part, center, radius, length, material, rear=True):
        vertices = {}
        for index in range(12):
            angle = index % 6 * math.pi / 3
            vertices[index] = [radius * math.cos(angle), radius * math.sin(angle),
                               length * (-.5 if index < 6 else .5)]
        faces = {}

        def face(indices, color):
            left, top = swatches[color]
            corners = [(left + shift, top + rise) for shift, rise in ((0, 0), (1, 0), (1, 1), (0, 1))]
            faces[len(faces)] = dict(vertices=indices, uv=dict(zip(indices, corners)))

        for index in range(6):
            following = (index + 1) % 6
            face([index, following, following + 6, index + 6], material)
        for start in (0, 3):
            cap = [(start + offset) % 6 for offset in range(4)]
            face(cap[::-1], material if rear else "dark")
            if rear:
                face([index + 6 for index in cap], material)
        mesh(part, dict(origin=[-center[0], *center[1:]], vertices=vertices, faces=faces), *texture.size)

    base = group("bay", [0, 14, 10])
    box(base, [0, 15.3, 10], [18, 4, 17], "edge")
    box(base, [0, 13.2, 10], [15, .4, 14], "dark")
    for side in (-1, 1):
        leaf = group("hatch_" + ("L" if side > 0 else "R"), [side * 7, 13, 10])
        box(leaf, [side * 3.52, 12.85, 10], [6.95, .5, 13.8], "shell")
        box(base, [side * 7.8, 13, 10], [1, .8, 15], "light")
    mount = group("yaw", [0, 6, 10])
    box(mount, [0, 12, 10], [6, 6, 6], "shell")
    box(mount, [0, 9, 10], [7, 1.2, 7], "edge")
    box(mount, [0, 7.9, 10], [6.6, 1.1, 6.6], "light")
    box(mount, [-.35, 5.55, 10], [4.1, 4.8, 5.6], "shell")
    box(mount, [2, 6, 10], [2, 2.8, 3], "edge")
    box(mount, [-4.85, 6.45, 10], [5.1, 7, 7.4], "light")
    box(mount, [-4.85, 10.05, 10], [5.45, .5, 7.7], "shell")
    box(mount, [-4.85, 3, 10], [5.3, .4, 7.6], "edge")
    box(mount, [-6.05, 8.95, 6.23], [.95, .45, .2], "dark")
    box(mount, [-5.85, 5.95, 6.12], [2.1, .4, .45], "edge")
    box(mount, [-3.12, 5.98, 6.08], [.6, 6.35, .45], "shell", [0, 0, -25])
    for lateral in (-6.6, -5.1):
        box(mount, [lateral, 6.45, 6.12], [.35, 1.1, .4], "shell")
    box(mount, [6.45, 6, 10], [1.15, 2, 2.2], "metal")
    for index in range(11):
        angle = index * math.pi / 10
        box(mount, [round(3.35 + 3.35 * math.cos(angle), 3), round(5.6 - 3.3 * math.sin(angle), 3), 10],
            [1, 1.1, 1.45], "edge" if index % 2 else "metal", [0, 0, index * 18])
    axis = [GUN_OFFSET, 6, 10]
    pitch = group("pitch", axis, mount)
    hex_tube(pitch, [GUN_OFFSET, 6, 11], 2.28, 6, "dark")
    hex_tube(pitch, [GUN_OFFSET, 6, 13.7], 2, 2.2, "metal")
    cluster = group("spin", axis, pitch)
    for index in range(6):
        angle = index * math.pi / 3
        hex_tube(cluster, [GUN_OFFSET + .93 * math.cos(angle), 6 + .93 * math.sin(angle), 1.9],
                 .32, 12.8, "metal", rear=False)
    for depth in (-3.4, 2, 7.4):
        hex_tube(cluster, [GUN_OFFSET, 6, depth], 1.47, .65, "edge")
    box(base, [0, 14, -14], [10, 3, 10], "edge")
    sensor = group("sensor", [0, 7, -14])
    box(sensor, [0, 11, -14], [5.8, 5, 5.8], "shell")
    eye = group("eye", [0, 7, -14], sensor)
    box(eye, [0, 7, -14], [6.2, 5.5, 5.6], "light")
    box(eye, [0, 7, -17], [5, 4, .6], "edge")
    for lateral, height, width in ((-1, 6.4, 2.3), (1.45, 6.4, 1.5), (.3, 8.25, 1.25)):
        box(eye, [lateral, height, -17.45], [width, width, .45], "lens")
    console = group("console", [-7, 28, -40])
    box(console, [-8, 27, -44.6], [5, 4, 2], "edge")
    box(console, [-6.1, 31, -42.1], [1.2, 6, 8], "dark")
    box(console, [-6.8, 31, -42.1], [.3, 4.8, 6.9], "lens")
    for sign in (-1, 1):
        box(console, [-6.99, 31, -42.1 + sign * .85], [.1, .13, .7], "key")
        box(console, [-6.99, 31 + sign * .85, -42.1], [.1, .7, .13], "key")
    for index in range(3):
        box(console, [-6.99, 32.75, -44.7 + index * .55], [.1, .27, .32], "light")
    box(console, [-7.1, 27.8, -40], [3.8, .7, 8.5], "metal")
    for index in range(4):
        box(console, [-7.7, 28.25, -42.7 + index], [.8, .35, .6], "key" if index else "light")
    box(console, [-8, 29, -37.4], [.6, 2, .6], "dark")


def configure(name):
    path = ROOT / f"data/xvp/sbw/vehicles/{name}.json"
    data = json.loads(path.read_bytes())
    data.update(PassengerWeaponStationPos=[0, .375, -.625], PassengerWeaponStationBarrelPos=[GUN_OFFSET / 16, 0, 0],
                PassengerWeaponStationControllerIndex=2, PassengerWeaponStationTurnSpeed=[12, 15],
                PassengerWeaponStationPitchRange=[-85, -4], PassengerWeaponStationYawRange=[-36000, 36000])
    seat = data["Seats"][2]
    seat.update(Weapons=["PassengerMachineGun"], Sensitivity=[.65, .8, .85], HasThermalImaging=True)
    seat["CameraPos"].update(Direction="Default", ZoomPosition=[0, .4375, .875],
                             ZoomDirection="WeaponStationBarrel")
    data["Weapons"]["PassengerMachineGun"] = dict(
        Name="weapon.xvp.idws", Icon="superbwarfare:textures/overlay/vehicle/weapon/icons/gun_7_62mm.png",
        DefaultFireMode="Auto", AvailableFireModes="Auto", DefaultZoom=3, Spread=1.5, RPM=1200,
        Damage=8, BypassesArmor=.3, Velocity=46, HeatPerShoot=.5, ShootAnimationTime=1,
        AmmoType="@RifleAmmo", Projectile="superbwarfare:projectile",
        ShootPos=dict(Transform="WeaponStationBarrel", Positions=[[0, 0, .94]], Directions=["WeaponStationBarrel"]),
        Crosshair="@VehicleCommonGunDynamic", CrosshairColor="0x66FF00", SoundRadius=16,
        SoundInfo=dict(Fire1P="superbwarfare:minigun_fire_1p", Fire3P="superbwarfare:minigun_fire_3p",
                       Fire3PFar="superbwarfare:minigun_far", Fire3PVeryFar="superbwarfare:minigun_veryfar"))
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    for variant in ("v_22", "osprey_hawk"):
        assets = ROOT / "assets/xvp"
        path = assets / f"models/bedrock/vehicle/{variant}.geo.json"
        model = json.loads(path.read_bytes())
        with Image.open(assets / f"textures/bedrock/vehicle/{variant}.png") as texture:
            build(model["minecraft:geometry"][0]["bones"], texture)
        path.write_text(json.dumps(model, separators=(",", ":")) + "\n", encoding="utf8")
        configure(variant)
