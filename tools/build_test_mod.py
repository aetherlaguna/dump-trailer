"""Build the dump trailer test package for Dirt Town Mod Loader 4."""

import argparse
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

from generate_model import NativeMesh, build_geometry

MOD_ID = "aetherlaguna_dump_trailer"
MESH_NAME = f"{MOD_ID}.mesh"
MANIFEST = f'''name = "AetherLaguna Dump Trailer"
version = "0.1.0"
author = "AetherLaguna"
description = "Original blockout for the native tipping trailer"
loader = "4.0"
game = ["25c710534b58"]
enabled = true
needs = ["machines/{MESH_NAME}"]

[[site_edit]]
file = "machines/tipping_trailer.toml"
find = 'file = "tipping_trailer.mesh"'
replace = 'file = "{MESH_NAME}"'

[[site_edit]]
file = "lang/pt-BR.toml"
find = 'to = "Reboque basculante"'
replace = 'to = "Reboque basculante (GD4-20HS)"'
'''


def build_package(mods_dir):
    output = mods_dir / MOD_ID
    # Stage alongside the destination so a running loader cannot see half the package.
    staging = mods_dir / f".{MOD_ID}-{uuid4().hex}"
    # Use the mods folder's ACL, without a private Windows tempfile ACL.
    staging.mkdir()
    try:
        package = staging / MOD_ID
        mesh = package / "override" / "machines" / MESH_NAME
        mesh.parent.mkdir(parents=True)
        with mesh.open("wb") as stream:
            native = NativeMesh(stream)
            build_geometry(native, stock=True)
            native.finish()
        (package / "mod.toml").write_text(MANIFEST, encoding="utf-8")
        # On Windows rename fails if the destination already exists.
        package.rename(output)
    finally:
        rmtree(staging)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mods_dir", type=Path, help="existing mods directory beside dirttown.exe")
    args = parser.parse_args()
    try:
        if not args.mods_dir.is_dir():
            raise FileNotFoundError(f"Mods folder does not exist: {args.mods_dir}")
        if (args.mods_dir / MOD_ID).exists():
            raise FileExistsError(f"Package already installed: {args.mods_dir / MOD_ID}")
        print(build_package(args.mods_dir.resolve()))
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
