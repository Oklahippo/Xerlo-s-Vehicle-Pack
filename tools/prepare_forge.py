# SPDX-License-Identifier: GPL-3.0-only
"""Prepare local development dependencies from the Forge 1.20.1 SBW all-in-one JAR."""
from io import BytesIO
from pathlib import Path
import argparse
import shutil
from zipfile import ZipFile

LIBS = Path(__file__).resolve().parents[1] / "libs"


def prepare(source):
    with ZipFile(source) as sbw:
        metadata = sbw.read("META-INF/mods.toml").decode()
        if 'version = "0.8.9.2"' not in metadata or "1.20.1" not in metadata:
            raise ValueError("Expected Superb Warfare 0.8.9.2 for Forge 1.20.1")
        sbm = sbw.read("META-INF/jarjar/simplebedrockmodel-2.5.1-forge-mc1.20.1.jar")
    with ZipFile(BytesIO(sbm)) as model:
        mae = model.read("META-INF/jarjar/mae-1.1.4.jar")
    LIBS.mkdir(exist_ok=True)
    dest = LIBS / "superbwarfare-0.8.9.2.jar"
    if source.resolve() != dest.resolve():
        shutil.copyfile(source, dest)
    (LIBS / "sbm-2.5.1.jar").write_bytes(sbm)
    (LIBS / "mae.jar").write_bytes(mae)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    prepare(parser.parse_args().jar)
