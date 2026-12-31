# SPDX-License-Identifier: GPL-3.0-only
"""Run the in-game regression client in a new disposable project. Requires a graphical desktop."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def stage(folder, mods):
    # Never reuse an existing run directory. No user config or saves are copied.
    for name in ("gradle", "libs", "src/main"):
        shutil.copytree(ROOT / name, folder / name)
    for name in ("gradlew", "gradlew.bat", "settings.gradle.kts", "build.gradle.kts", "gradle.properties"):
        shutil.copy2(ROOT / name, folder / name)
    for source in (ROOT / "tools/qa").glob("*.java"):
        shutil.copy2(source, folder / "src/main/java/tech/xvp" / source.name)
    run = folder / "run"
    (run / "mods").mkdir(parents=True)
    for mod in mods:
        if not mod.is_file() or mod.suffix != ".jar":
            raise ValueError(f"Expected a local mod JAR, got {mod}")
        shutil.copy2(mod, run / "mods")
    neo = (ROOT / "src/main/resources/META-INF/neoforge.mods.toml").is_file()
    version = 3955 if neo else 3465
    (run / "options.txt").write_text(
        f"version:{version}\nonboardAccessibility:false\npauseOnLostFocus:false\n"
        "enableVsync:false\nrenderDistance:5\nsimulationDistance:5\nguiScale:2\n"
        "overrideWidth:1280\noverrideHeight:720\nmaxFps:120\nnarrator:0\n", encoding="utf8")
    (run / "xvp-qa-only").touch()
    # A real pack override with a partially transparent atlas of the same size.
    pack = run / "resourcepacks/xvp-qa-override"
    textures = "assets/xvp/textures/bedrock/vehicle"
    (pack / textures).mkdir(parents=True)
    (pack / "pack.mcmeta").write_text(json.dumps({"pack": {
        "pack_format": 34 if neo else 15, "description": "XVP material regression"}}), encoding="utf8")
    shutil.copy2(ROOT / "src/main/resources" / textures / "borsuk.png", pack / textures / "m1e3.png")


def test(folder, args):
    stage(folder, args.mod)
    if args.stage_only:
        return 0
    wrapper = folder / ("gradlew.bat" if os.name == "nt" else "gradlew")
    command = [str(wrapper), "--console=plain"]
    if args.offline:
        command.append("--offline")
    with (folder / "regression.log").open("wb") as log:
        status = subprocess.run([*command, "runClient"], cwd=folder, stdout=log, stderr=subprocess.STDOUT)
    lines = (folder / "regression.log").read_text("utf8", errors="replace").splitlines()
    for line in lines:
        if "XVP-QA " in line:
            print(line)
    if status.returncode or not any("XVP-QA PASS" in line for line in lines):
        print("\n".join(lines[-40:]), file=sys.stderr)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Keep the project and log in this new folder")
    parser.add_argument("--stage-only", action="store_true", help="Prepare an isolated folder without launching")
    parser.add_argument("--mod", action="append", type=Path, default=[], help="Additional local compatibility mod")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if args.output:
        dest = args.output.resolve()
        if dest.is_relative_to(ROOT):
            parser.error("Choose a new folder outside the development tree")
        dest.mkdir(parents=True, exist_ok=False)
        return test(dest, args)
    if args.stage_only:
        parser.error("--stage-only requires --output")
    with tempfile.TemporaryDirectory(prefix="xvp-qa-") as directory:
        return test(Path(directory), args)


if __name__ == "__main__":
    sys.exit(main())
