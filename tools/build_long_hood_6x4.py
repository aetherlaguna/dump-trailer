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
HOIST_BASE = (1.00, -1.05)
HOIST_TIP = (1.02, -6.172)
HOIST_TOP = (1.71, 5.062)
MAX_TIP_DEG = 50
SUSPENSION_MAX = 0.235
SUSPENSION_FREQ = 2.20
SUSPENSION_DAMPING = 0.80
TYRE_FREQ = 3.00
HOIST_TUBES = ("hoist_lo", "hoist_s1", "hoist_s2", "hoist_s3", "hoist_hi")


def stretch(z):
    return z - STRETCH * min(1, max(0, (-1.20 - z) / 2.57))


def hoist_top_z():
    return stretch(HOIST_TIP[1] + HOIST_TOP[1]) - stretch(HOIST_TIP[1])


def hoist_length(tip_z, top_z, angle):
    angle = math.radians(angle)
    y = HOIST_TIP[0] - HOIST_BASE[0] + HOIST_TOP[0] * math.cos(angle) + top_z * math.sin(angle)
    z = tip_z - HOIST_BASE[1] - HOIST_TOP[0] * math.sin(angle) + top_z * math.cos(angle)
    return math.hypot(y, z)


def hoist_poses():
    # Each moving stage follows a quarter of the line between the actual two pins.
    tip_z = stretch(HOIST_TIP[1])
    top_z = hoist_top_z()
    poses = {"hoist_hi": (HOIST_TOP[0], top_z)}
    for stage in range(1, 4):
        fraction = stage / 4
        poses[f"hoist_r{stage}"] = (
            HOIST_BASE[0] + (HOIST_TIP[0] - HOIST_BASE[0]) * fraction,
            HOIST_BASE[1] + (tip_z - HOIST_BASE[1]) * fraction,
        )
        poses[f"hoist_s{stage}"] = (HOIST_TOP[0] * fraction, top_z * fraction)
    return poses


def verify_hoist_overlap(bounds, tube_scale):
    # The cap at the moving end points back toward the chassis; the other tubes point up.
    assert all(name in bounds for name in HOIST_TUBES)
    for angle in range(MAX_TIP_DEG + 1):
        length = hoist_length(stretch(HOIST_TIP[1]), hoist_top_z(), angle)
        spans = []
        for index, name in enumerate(HOIST_TUBES):
            lo, hi = bounds[name]
            anchor = length * index / 4
            if name == "hoist_hi":
                lo, hi = -hi, -lo
            spans.append((anchor + lo * tube_scale, anchor + hi * tube_scale))
        for (_, end), (start, _) in zip(spans, spans[1:]):
            if end - start < 0.025:
                raise ValueError(f"Telescopic stages lose overlap at {angle} degrees")


def build_mesh(source):
    parts, ranges, vertices, indices = mesh_sections(source)
    names = {part_name(part): i for i, part in enumerate(parts)}
    bed = names["bed"]
    output = list(parts)
    geometry = bytearray(vertices)
    poses = hoist_poses()
    original_length = hoist_length(HOIST_TIP[1], HOIST_TOP[1], MAX_TIP_DEG)
    new_length = hoist_length(stretch(HOIST_TIP[1]), hoist_top_z(), MAX_TIP_DEG)
    tube_scale = new_length / original_length
    # The two closed pin positions move together, so the donor rest rotations still apply.
    for i, part in enumerate(parts):
        name = part_name(part)
        if name in poses:
            y, z = poses[name]
            output[i] = (*part[:3], y, z, *part[5:])
        elif i and part[1] == -1 and name != "chain_link":
            output[i] = (*part[:4], stretch(part[4]), *part[5:])
    bounds = {}
    for owner, _, start, count, base in ranges:
        name = part_name(parts[owner])
        if owner not in (0, bed) and name not in HOIST_TUBES:
            continue
        pivot = parts[bed][4] if owner == bed else 0
        for index in set(struct.unpack_from(f"<{count}I", indices, start * 4)):
            offset = (base + index) * VERTEX.size
            x, y, z, nx, ny, nz, *color = VERTEX.unpack_from(vertices, offset)
            if name in HOIST_TUBES:
                lo, hi = bounds.get(name, (z, z))
                bounds[name] = (min(lo, z), max(hi, z))
                z *= tube_scale
                nz /= tube_scale
            else:
                if -3.77 < pivot + z < -1.20:
                    nz /= 1 + STRETCH / 2.57
                z = stretch(pivot + z) - stretch(pivot)
            norm = math.hypot(nx, ny, nz) or 1
            VERTEX.pack_into(geometry, offset, x, y, z, nx / norm, ny / norm, nz / norm, *color)
    verify_hoist_overlap(bounds, tube_scale)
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
    item = re.sub(r"^suspension_max = .+$", f"suspension_max = {SUSPENSION_MAX}", item, flags=re.M)
    item = re.sub(r"^suspension_freq = .+$", f"suspension_freq = {SUSPENSION_FREQ}", item, flags=re.M)
    item = re.sub(r"^suspension_damping = .+$", f"suspension_damping = {SUSPENSION_DAMPING}", item, flags=re.M)
    item = re.sub(r"^tyre_freq = .+$", f"tyre_freq = {TYRE_FREQ}", item, flags=re.M)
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
    hoist = hoist.replace("TIP_Z = 1.02, -6.172", f"TIP_Z = 1.02, {stretch(HOIST_TIP[1]):.7g}")
    hoist = hoist.replace("TOP_Z = 1.71, 5.062",
                          f"TOP_Z = 1.71, {hoist_top_z():.7g}")
    conf = tomllib.loads(item)
    original = tomllib.loads((donor / f"{STEM}.toml").read_text(encoding="utf-8"))
    assert conf["road_drive"] == original["road_drive"]
    assert conf["bogie"] == original["bogie"]
    assert conf["wheels"] == {
        **original["wheels"],
        "suspension_max": SUSPENSION_MAX,
        "suspension_freq": SUSPENSION_FREQ,
        "suspension_damping": SUSPENSION_DAMPING,
        "tyre_freq": TYRE_FREQ,
    }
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
version = 5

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
