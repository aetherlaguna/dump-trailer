"""Build the local extended Long Hood 6x4 from the installed donor mod."""
import argparse
import math
from pathlib import Path
import re
from shutil import copy2, rmtree
import struct
from uuid import uuid4
import tomllib

from build_benson_tow_probe import PART, RANGE, VERTEX, mesh_sections, part_name

MOD_ID = "aetherlaguna_long_hood_6x4"
NAME = "Long Hood 6x4 Alongado"
STRETCH = 1.40
STEM = "hooklift_d379"


def stretch(z):
    return z - STRETCH * min(1, max(0, (-1.20 - z) / 2.57))


def build_mesh(source):
    parts, ranges, vertices, indices = mesh_sections(source)
    names = {part_name(part): i for i, part in enumerate(parts)}
    bed = names["bed"]
    output = list(parts)
    geometry = bytearray(vertices)
    for i, part in enumerate(parts):
        name = part_name(part)
        if i and part[1] == -1 and name != "chain_link":
            output[i] = (*part[:4], stretch(part[4]), *part[5:])
        elif name == "hoist_hi" or name.startswith("hoist_s"):
            parent_z = parts[part[1]][4]
            output[i] = (*part[:4], stretch(parent_z + part[4]) - stretch(parent_z), *part[5:])
    for owner, _, start, count, base in ranges:
        if owner not in (0, bed):
            continue
        pivot = parts[bed][4] if owner == bed else 0
        for index in set(struct.unpack_from(f"<{count}I", indices, start * 4)):
            offset = (base + index) * VERTEX.size
            x, y, z, nx, ny, nz, *color = VERTEX.unpack_from(vertices, offset)
            if -3.77 < pivot + z < -1.20:
                nz /= 1 + STRETCH / 2.57
                norm = math.hypot(nx, ny, nz) or 1
                nx, ny, nz = nx / norm, ny / norm, nz / norm
            VERTEX.pack_into(geometry, offset, x, y, stretch(pivot + z) - stretch(pivot),
                             nx, ny, nz, *color)
    return b"".join((struct.pack("<4s5I", b"DIGM", 2, len(output), len(ranges),
                               len(geometry) // VERTEX.size, len(indices) // 4),
                     *(PART.pack(*p) for p in output), *(RANGE.pack(*r) for r in ranges),
                     geometry, indices))


def move_coordinates(text):
    keys = r"\b(?:at|origin|center_of_mass|pivot|foot|bend|top|chain_eye)"
    return re.sub(rf"({keys}\s*=\s*\[-?[\d.]+,\s*-?[\d.]+,\s*)(-?[\d.]+)(\])",
                  lambda m: f"{m[1]}{stretch(float(m[2])):.7g}{m[3]}", text)


def build_item(source):
    item = move_coordinates(source)
    item = re.sub(r"(?<!\w)((?:front_z|chute_z|lip_z|z) = )(-[\d.]+)",
                  lambda m: f"{m[1]}{stretch(float(m[2])):.7g}", item)
    item = item.replace(f"[0.475, 0.304, 4.355], at = [0, 0.734, {stretch(-2.095):.7g}]",
                        "[0.475, 0.304, 5.055], at = [0, 0.734, -2.795]")
    item = item.replace('name = "Long-hood dump truck"', f'name = "{NAME}"', 1)
    item = re.sub(r"^coarse = .*\n", "", item, flags=re.M)
    return item


def build_walk(source, mesh):
    checksum = 0xcbf29ce484222325
    for byte in mesh:
        checksum = ((checksum ^ byte) * 0x100000001b3) & 0xffffffffffffffff
    header, *hulls = source.split("[[hull]]")
    chunks = [re.sub(r'mesh_hash = ".*?"', f'mesh_hash = "{checksum:016x}"', header)]
    for hull in hulls:
        entry = tomllib.loads(hull)
        points = entry["points"]
        pivot = -6.172 if entry["body"] == 1 else 0
        points[2::3] = [stretch(pivot + z) - stretch(pivot) for z in points[2::3]]
        values = ", ".join(f"{value:.7g}" for value in points)
        chunks.append("[[hull]]" + re.sub(r"points = \[.*?\]", f"points = [{values}]", hull))
    return "".join(chunks)


def install(donor, mods):
    target = mods / MOD_ID
    if target.exists():
        raise FileExistsError(target)
    mesh = build_mesh((donor / f"{STEM}.mesh").read_bytes())
    item = build_item((donor / f"{STEM}.toml").read_text(encoding="utf-8"))
    rig = move_coordinates((donor / f"{STEM}_rig.toml").read_text(encoding="utf-8"))
    walk = build_walk((donor / f"{STEM}.walk.toml").read_text(encoding="utf-8"), mesh)
    hoist = (donor / "hoist.luau").read_text(encoding="utf-8")
    hoist = hoist.replace("TIP_Z = 1.02, -6.172", f"TIP_Z = 1.02, {stretch(-6.172):.7g}")
    hoist = hoist.replace("TOP_Z = 1.71, 5.062",
                          f"TOP_Z = 1.71, {stretch(-1.11) - stretch(-6.172):.7g}")
    conf = tomllib.loads(item)
    original = tomllib.loads((donor / f"{STEM}.toml").read_text(encoding="utf-8"))
    assert conf["road_drive"] == original["road_drive"]
    assert conf["bogie"] == original["bogie"]
    assert [a["name"] for a in conf["axle"]] == conf["road_drive"][0]["axles"]
    assert all(a["body"] == "chassis" for a in conf["axle"])
    assert conf["joint"][0]["at"] == conf["body"][1]["origin"]
    assert abs(conf["body"][1]["origin"][2] - original["body"][1]["origin"][2] + STRETCH) < 1e-6
    parts = {part_name(p) for p in mesh_sections(mesh)[0]}
    wheels = tomllib.loads(rig)["road_wheel"]
    assert {wheel["wheel"] for wheel in wheels} == set(range(6))
    assert {wheel["part"] for wheel in wheels} <= parts
    assert tomllib.loads(walk)["hull"]
    stage = mods / f".{MOD_ID}-{uuid4().hex}"
    stage.mkdir()
    try:
        for path in donor.iterdir():
            if path.suffix.lower() in (".wav", ".jpg") or path.name in ("cab.luau", "safety.luau"):
                copy2(path, stage / path.name)
        (stage / f"{STEM}.mesh").write_bytes(mesh)
        for filename, contents in {
            f"{STEM}.toml": item,
            f"{STEM}_rig.toml": rig,
            f"{STEM}.walk.toml": walk,
            "hoist.luau": hoist,
            "mod.toml": f"""format = 2
id = "{MOD_ID}"
name = "{NAME}"
author = "AetherLaguna (variant), keemm4 (original)"
version = 1

[[item]]
id = "{MOD_ID}"
file = "{STEM}.toml"
""",
        }.items():
            (stage / filename).write_text(contents, encoding="utf-8")
        stage.rename(target)
    finally:
        if stage.exists():
            rmtree(stage)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor", required=True, type=Path)
    parser.add_argument("--mods-dir", required=True, type=Path)
    args = parser.parse_args()
    print(install(args.donor, args.mods_dir))
