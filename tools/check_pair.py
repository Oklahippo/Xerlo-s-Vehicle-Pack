# SPDX-License-Identifier: GPL-3.0-only
"""Compare both XVP trees and archives. Optional wrapper builds. Requires Python 3.11+."""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

RES = Path("src/main/resources")
HIDDEN = {"mv_75a", "comanche_beast", "m1e3"}
SBW = "0.8.9.2"


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def require(self, condition, message):
        if not condition:
            self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)


def get_version(root):
    for line in (root / "gradle.properties").read_text("utf-8-sig").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "mod_version":
            return value.strip()
    raise ValueError(f"No mod_version in {root}")


def collect(root, subtree):
    base = root / RES / subtree
    if not base.is_dir():
        raise ValueError(f"Missing {base}")
    return {path.relative_to(base).as_posix(): path for path in base.rglob("*") if path.is_file()}


def content(name, data):
    """Git checkouts may use CRLF while source archives use LF. Binary assets stay exact."""
    return data.replace(b"\r\n", b"\n") if name.endswith(".json") else data


def compare_data(forge, neo, report):
    for folder in ("data/xvp/sbw", "assets/xvp"):
        one, two = [collect(root, folder) for root in (forge, neo)]
        for key in sorted(one.keys() ^ two.keys()):
            report.require(False, f"Missing counterpart {folder}/{key}")
        for key in sorted(one.keys() & two.keys()):
            left, right = one[key].read_bytes(), two[key].read_bytes()
            if content(key, left) == content(key, right):
                continue
            if key.endswith(".json") and json.loads(left) == json.loads(right):
                report.warn(f"Formatting differs: {folder}/{key}")
            else:
                report.require(False, f"Asset mismatch: {folder}/{key}")
    left = collect(forge, "data/xvp/recipes")
    right = collect(neo, "data/xvp/recipe")
    report.require(left.keys() == right.keys(), "Recipe filename sets differ")
    for key in sorted(left.keys() & right.keys()):
        if not key.endswith(".json"):
            continue
        a = json.loads(left[key].read_bytes().replace(b"#forge:", b"#c:"))
        b = json.loads(right[key].read_bytes())
        report.require(a == b, f"Recipe differs after tag normalization: {key}")


def compare_code(forge, neo, report):
    # Loader event APIs, registration, packet codecs and platform-specific overrides.
    platform = {"XvpMod.java", "XvpVehicle.java", "Ly1.java", "Kf51.java", "Object787.java",
                "Comanche.java", "Client.java", "Zbd100.java", "BombSight.java", "GuidedBomb.java",
                "Osprey.java", "F35B.java", "M1E3.java", "Guidance.java"}
    src = Path("src/main/java/tech/xvp")
    left, right = [{f.relative_to(root / src).as_posix(): f for f in (root / src).rglob("*.java")}
                   for root in (forge, neo)]
    report.require(left.keys() == right.keys() and bool(left), "Java source sets differ or are empty")
    shared = (left.keys() & right.keys()) - platform
    for name in sorted(shared):
        report.require(left[name].read_text("utf8") == right[name].read_text("utf8"), f"Shared code drift: {name}")
    for name in ("check_pair", "check_reexport", "run_regression", "build_mv75", "build_v22",
                 "optimize_public", "vehicle_lods", "vehicle_style", "fire_rig", "bake_vehicle_light",
                 "zbd_surface", "hawk_stores", "osprey_idws"):
        path = Path("tools") / (name + ".py")
        report.require((forge / path).read_text("utf8") == (neo / path).read_text("utf8"),
                       f"Shared tooling drift: {name}")
    print(f"Shared Java files checked: {len(shared)}")


def check_branch(root, label, version, jars, report, *, sources_only=False, artifact=None):
    neoforge = label == "NeoForge"
    mc = "1.21.1" if neoforge else "1.20.1"
    loader = "neoforge" if neoforge else "forge"
    metadata = "META-INF/neoforge.mods.toml" if neoforge else "META-INF/mods.toml"
    base = root / RES
    models = collect(root, "assets/xvp/sbw/vehicles")
    definitions = collect(root, "data/xvp/sbw/vehicles")
    recipes = collect(root, "data/xvp/" + ("recipe" if neoforge else "recipes"))
    report.require(models.keys() == definitions.keys() and bool(models), f"{label} vehicle lists")
    report.require({k[:-5] for k in definitions} - HIDDEN == {k[:-5] for k in recipes}, f"{label} recipe coverage")
    report.require(all(name + ".json" in definitions for name in HIDDEN), f"{label} hidden vehicle definitions")
    registration = (root / "src/main/java/tech/xvp/XvpMod.java").read_text("utf8")
    exposed = re.findall(r"containers\.add\((\w+)\)", registration)
    report.require(len(set(exposed)) == len(recipes) and not {"MV75", "COMANCHE_BEAST", "M1E3"}.intersection(exposed),
                   f"{label} creative vehicle list")
    num_models = 0
    for key, config in sorted(models.items()):
        levels = json.loads(config.read_bytes())["Models"]
        report.require([m.get("LODDistance", 0) for m in levels] == [0, 16, 24, 32, 64], f"{label} LOD {key}")
        report.require(len(set(m["Model"] for m in levels)) == 5, f"{label} repeated model {key}")
        for entry in levels:
            for field in ("Model", "Texture"):
                name = entry[field]
                report.require(name.startswith("xvp:") and (base / "assets/xvp" / name[4:]).is_file(),
                               f"{label} missing {name}")
        num_models += len(levels)
    mv = json.loads(definitions["mv_75a.json"].read_bytes())
    inherited = [key for key in mv if key.startswith("PassengerWeaponStation")]
    report.require(not inherited, f"{label} MV-75A inherited station fields: {inherited}")
    template = (base / "XVP.md").read_text("utf8")
    report.require(template.splitlines()[0].endswith(" ${mod_version}"), f"{label} XVP.md version template")
    if sources_only:
        print(f"{label}: {len(definitions)} vehicles, {num_models} model references, {len(recipes)} recipes")
        return
    expected = f"XVP-{version}-mc{mc}-{label}-sbw{SBW}.jar"
    location = jars if jars else root / "build/libs"
    path = artifact if artifact is not None else location / expected
    report.require(path.name == expected, f"{label} unexpected name {path.name}, expected {expected}")
    if not path.is_file():
        report.require(False, f"Missing {path}")
        return
    with zipfile.ZipFile(path) as pack:
        names = set(pack.namelist())
        report.require(pack.testzip() is None, f"{label} damaged archive")
        for name, count in collections.Counter(pack.namelist()).items():
            report.require(count == 1, f"{label} duplicate entry {name}")
            if name.endswith(".class"):
                source = name.removesuffix(".class").split("$", 1)[0] + ".java"
                report.require(source.startswith("tech/xvp/") and (root / "src/main/java" / source).is_file(),
                               f"{label} untracked or external class {name}")
            if name.endswith((".jar", ".bbmodel", ".jfr", ".log")) or "saves/" in name or (
                name.endswith(".class") and re.search(r"(?:Probe|AuditCheck|AuditScene|AuditPass|RegressionClient|BenchmarkClient)(?:[$.]|$)", name)
            ):
                report.require(False, f"{label} unexpected archive entry {name}")
        toml = tomllib.loads(pack.read(metadata).decode())
        mod = next(item for item in toml["mods"] if item["modId"] == "xvp")
        report.require(mod["version"] == version, f"{label} metadata version {mod['version']} != {version}")
        dependencies = {d["modId"]: d.get("versionRange") for d in toml["dependencies"]["xvp"]}
        report.require(dependencies.get("superbwarfare") == "[" + SBW + "]" and loader in dependencies,
                       f"{label} dependency metadata")
        report.require(dependencies.get("minecraft") == "[" + mc + "]", f"{label} Minecraft dependency")
        for sub in ("assets/xvp", "data/xvp"):
            project = {sub + "/" + k: f for k, f in collect(root, sub).items()}
            packaged = {k for k in names if k.startswith(sub + "/") and not k.endswith("/")}
            for name in sorted(packaged ^ project.keys()):
                report.require(False, f"{label} archive inventory {name}")
            for name in sorted(packaged & project.keys()):
                report.require(content(name, pack.read(name)) == content(name, project[name].read_bytes()),
                               f"{label} stale file {name}")
        source_mixins = (base / "xvp.mixins.json").read_bytes()
        report.require(content("xvp.mixins.json", pack.read("xvp.mixins.json")) == content("xvp.mixins.json", source_mixins),
                       f"{label} mixin config mismatch")
        mixins = json.loads(source_mixins)
        for cls in mixins["mixins"] + mixins["client"]:
            name = (mixins["package"] + "." + cls).replace(".", "/") + ".class"
            report.require(name in names, f"{label} missing mixin {name}")
        readme = pack.read("XVP.md").decode("utf8").splitlines()
        report.require(readme == template.replace("${mod_version}", version).splitlines(),
                       f"{label} XVP.md does not match version {version}")
        for src in (root / "src/main/java/tech/xvp").rglob("*.java"):
            name = src.relative_to(root / "src/main/java").with_suffix(".class").as_posix()
            report.require(name in names, f"{label} missing compiled class {name}")
    print(f"{label}: {len(definitions)} vehicles, {num_models} model references, {len(recipes)} recipes, {path.name}")


def build_branch(root, label, version, offline, clean):
    neo = label == "NeoForge"
    mc = "1.21.1" if neo else "1.20.1"
    jdk = "JAVA21_HOME" if neo else "JAVA17_HOME"
    env = os.environ.copy()
    if jdk in env:
        env["JAVA_HOME"] = env[jdk]
        env["PATH"] = os.path.join(env[jdk], "bin") + os.pathsep + env["PATH"]
    wrapper = root.resolve() / ("gradlew.bat" if os.name == "nt" else "gradlew")
    command = [str(wrapper), "--console=plain"]
    if offline:
        command.append("--offline")
    if clean:
        command.append("clean")
    check = [sys.executable, "tools/check_assets.py"]
    subprocess.run(check, cwd=root, env=env, check=True)
    subprocess.run([*command, "build"], cwd=root, env=env, check=True)
    artifact = f"build/libs/XVP-{version}-mc{mc}-{label}-sbw{SBW}.jar"
    subprocess.run([*check, artifact], cwd=root, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forge", type=Path)
    parser.add_argument("neo", type=Path)
    parser.add_argument("--jars", type=Path, help="Directory with both JARs, defaults to each build/libs")
    parser.add_argument("--build", action="store_true", help="Run each Gradle wrapper using JAVA17_HOME / JAVA21_HOME")
    parser.add_argument("--offline", action="store_true", help="Use only cached Gradle dependencies")
    parser.add_argument("--clean", action="store_true", help="Clean each build directory before building")
    parser.add_argument("--sources-only", action="store_true", help="Compare both trees before building")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    args = parser.parse_args()
    if sum(map(bool, [args.sources_only, args.jars, args.build])) > 1:
        parser.error("Choose one of --sources-only, --jars or --build")
    if (args.clean or args.offline) and not args.build:
        parser.error("--clean and --offline require --build")
    report = Report()
    try:
        version = get_version(args.forge)
        report.require(version == get_version(args.neo), "Project versions differ")
        compare_data(args.forge, args.neo, report)
        compare_code(args.forge, args.neo, report)
        for root, label in [(args.forge, "Forge"), (args.neo, "NeoForge")]:
            if args.build and not report.errors:
                build_branch(root, label, version, args.offline, args.clean)
            check_branch(root, label, version, args.jars, report, sources_only=args.sources_only)
    except (OSError, ValueError, TypeError, KeyError, IndexError, StopIteration,
            subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        report.require(False, f"{type(exc).__name__} {exc}")
    for warning in report.warnings:
        print("WARN", warning)
    for error in report.errors:
        print("ERROR", error)
    print(f"{len(report.errors)} errors, {len(report.warnings)} warnings")
    return int(bool(report.errors or args.strict and report.warnings))


if __name__ == "__main__":
    sys.exit(main())
