# SPDX-License-Identifier: GPL-3.0-only
"""Repeat the tiltrotor and shading exports in a private tree, comparing every generated file."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_pair import content

ROOT = Path(__file__).resolve().parents[1]


def hashes(root):
    result = {}
    for base in ("art/shading_baseline", "src/main/resources"):
        for path in (root / base).rglob("*"):
            if path.is_file():
                result[path.relative_to(root)] = sha256(content(path.name, path.read_bytes())).digest()
    return result


def verify(root, sbw):
    for name in ("art", "src/main/resources", "tools"):
        shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))

    def run(name, *args):
        subprocess.run([sys.executable, "tools/" + name + ".py", *args], cwd=root, check=True)

    reference = hashes(ROOT)
    for iteration in (1, 2):
        run("build_v22", "art/v_22/MV-22_Detail.bbmodel")
        run("build_v22", "art/v_22/Osprey_Hawk.bbmodel")
        if sbw:
            run("build_mv75", "art/mv_75a/MV75A_v06.bbmodel", str(sbw))
        run("bake_vehicle_light")
        run("optimize_public")
        current = hashes(root)
        differences = sorted(k for k in reference.keys() | current.keys() if reference.get(k) != current.get(k))
        if differences:
            raise SystemExit(f"Re-export {iteration} differs:\n" + "\n".join(map(str, differences)))
        print(f"Re-export {iteration} matches {len(current)} files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sbw", type=Path, help="SBW 0.8.9.2 Forge source ZIP for full MV-75A re-export")
    args = parser.parse_args()
    if args.sbw is None:
        print("MV-75A uses the shading baseline (supply --sbw to re-export its source model)")
    with TemporaryDirectory(prefix="xvp-art-") as folder:
        verify(Path(folder), args.sbw.resolve() if args.sbw else None)
