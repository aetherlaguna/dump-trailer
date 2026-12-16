"""Build a reversible Benson towing probe over the stock wheeled crusher."""

import argparse
import math
from pathlib import Path
from runpy import run_path
from shutil import rmtree
import struct
import tomllib
from uuid import uuid4

from benson_reference_mesh import components


MOD_ID = "benson_tow_probe"
MESH_NAME = "benson_tow_probe.mesh"
BODY_PARTS = {"trailer_frame", "bed", "tailgate", "hooklift_rear_module"}
STOCK_PARTS = {"wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr", "jack_leg"}
PART = struct.Struct("<32si7f")
RANGE = struct.Struct("<5I")
VERTEX = struct.Struct("<6f4B")


def mesh_sections(data):
    magic, version, part_count, range_count, vertex_count, index_count = struct.unpack_from("<4s5I", data)
    if magic != b"DIGM" or version not in (2, 4):
        raise ValueError("Expected a Dirt Town DIGM mesh")
    range_start = 24 + part_count * PART.size
    vertex_start = range_start + range_count * RANGE.size
    index_start = vertex_start + vertex_count * VERTEX.size
    if len(data) < index_start + index_count * 4:
        raise ValueError("Truncated mesh")
    parts = [PART.unpack_from(data, 24 + i * PART.size) for i in range(part_count)]
    ranges = [RANGE.unpack_from(data, range_start + i * RANGE.size) for i in range(range_count)]
    vertices = memoryview(data)[vertex_start:index_start]
    indices = memoryview(data)[index_start:index_start + index_count * 4]
    return parts, ranges, vertices, indices


def part_name(part):
    return part[0].rstrip(b"\0").decode("ascii")


def build_mesh(crusher, benson):
    stock_parts, stock_ranges, stock_vertices, stock_indices = mesh_sections(crusher)
    custom_parts, custom_ranges, custom_vertices, custom_indices = mesh_sections(benson)
    if part_name(stock_parts[0]) != "body":
        raise ValueError("Unexpected wheeled crusher body layout")
    names = {part_name(part): part for part in custom_parts}
    front, rear = (names[name] for name in ("axle_mid", "axle_rear"))
    shift_z = -(front[4] + rear[4]) / 2
    shift_y = 0.672 - (front[3] + rear[3]) / 2
    ranges = []
    vertices = bytearray()
    indices = bytearray()

    def copy_mesh_range(row, part_id, slot, source_vertices, source_indices, origin,
                        recolour=False, selected=None, fit_body=False, colour=None):
        _, _, start, count, base = row
        source = selected if selected is not None else struct.unpack_from(f"<{count}I", source_indices, start * 4)
        count = len(source)
        unique = {index: i for i, index in enumerate(dict.fromkeys(source))}
        ranges.append((part_id, slot, len(indices) // 4, count, len(vertices) // VERTEX.size))
        for i in unique:
            x, y, z, nx, ny, nz, r, g, b, alpha = VERTEX.unpack_from(source_vertices, (base + i) * VERTEX.size)
            if colour is not None:
                r, g, b = colour
            elif recolour:
                r, g, b = tuple(round(c * factor) for c, factor in zip((r, g, b), (0.72, 0.74, 0.76)))
            z += origin[2]
            if fit_body and z > 0.78:
                scale = 0.32
                z = 0.78 + (z - 0.78) * scale
                nz /= scale
                length = math.hypot(nx, ny, nz)
                if length:
                    nx, ny, nz = nx / length, ny / length, nz / length
            vertices.extend(VERTEX.pack(x + origin[0], y + origin[1], z,
                                        nx, ny, nz, r, g, b, alpha))
        for i in source:
            indices.extend(struct.pack("<I", unique[i]))

    # The Benson is visually fixed during this towing probe. The stock hubs and jack keep their rig.
    for row in custom_ranges:
        part = custom_parts[row[0]]
        if part_name(part) not in BODY_PARTS:
            continue
        if part[1] != -1:
            raise ValueError("Expected root Benson body parts")
        _, _, x, y, z, *_ = part
        slot = 10 if row[1] == 0 else row[1]
        selected = None
        if part_name(part) == "hooklift_rear_module":
            _, _, start, count, base = row
            raw = struct.unpack_from(f"<{count}I", custom_indices, start * 4)
            positions = {i: VERTEX.unpack_from(custom_vertices, (base + i) * VERTEX.size)[:3]
                         for i in set(raw)}
            faces = [raw[i:i + 3] for i in range(0, count, 3)]
            selected = [
                index for group, ((x0, x1), (y0, y1), (z0, z1)) in components(faces, positions)
                if not (len(group) > 6000 and -0.23 <= x0 < 0 < x1 <= 0.23
                        and 0.30 <= y0 < y1 <= 0.92 and z0 < -6.3 and z1 < -5.6)
                for face in group for index in face
            ]
        if selected is None or selected:
            copy_mesh_range(row, 0, slot, custom_vertices, custom_indices,
                            (x, y + shift_y, z + shift_z), recolour=row[1] == 0,
                            selected=selected, fit_body=True)
    drawbar_triangles = 0
    eye_triangles = 0
    for row in stock_ranges:
        owner, slot, start, count, base = row
        if part_name(stock_parts[owner]) in STOCK_PARTS:
            copy_mesh_range(row, owner, slot, stock_vertices, stock_indices, (0, 0, 0))
        if owner != 0:
            continue

        # Keep the complete drawbar and eye at their stock positions.
        raw = struct.unpack_from(f"<{count}I", stock_indices, start * 4)
        positions = {i: VERTEX.unpack_from(stock_vertices, (base + i) * VERTEX.size)[:3]
                     for i in set(raw)}
        faces = [raw[i:i + 3] for i in range(0, count, 3)]
        selected, eye = [], []
        for group, ((x0, x1), (y0, y1), (z0, z1)) in components(faces, positions):
            if (-0.65 <= x0 <= x1 <= 0.65 and 0.93 <= y0 <= y1 <= 1.15
                    and 2.80 <= z0 <= z1 <= 5.42 and z1 >= 4.9):
                target = eye if z0 >= 5.20 else selected
                target.extend(index for face in group for index in face)
        if selected:
            drawbar_triangles += len(selected) // 3
            copy_mesh_range(row, 0, slot, stock_vertices, stock_indices, (0.0, 0.0, 0.0),
                            selected=selected)
        if eye:
            eye_triangles += len(eye) // 3
            copy_mesh_range(row, 0, 10, stock_vertices, stock_indices, (0.0, 0.0, 0.0),
                            selected=eye, colour=(232, 176, 23))
    if drawbar_triangles < 400 or eye_triangles < 150:
        raise ValueError("Stock crusher drawbar or eye geometry was not found")

    # Empty stock nodes remain available for references from the native crusher rig.
    return b"".join((
        struct.pack("<4s5I", b"DIGM", 2, len(stock_parts), len(ranges),
                    len(vertices) // VERTEX.size, len(indices) // 4),
        *(PART.pack(*part) for part in stock_parts),
        *(RANGE.pack(*row) for row in ranges), vertices, indices,
    ))


def build_manifest(crusher_toml, portuguese):
    edits = [
        ("machines/wheeled_crusher.toml", 'file = "wheeled_crusher.mesh"', f'file = "{MESH_NAME}"'),
        ("lang/pt-BR.toml", 'to = "Britador sobre rodas"', 'to = "Benson - Teste de reboque"'),
    ]
    manifest = f"""name = "Benson - Teste de reboque"
version = "0.4.0"
author = "AetherLaguna"
description = "Temporary Benson model on the stock towable crusher"
loader = "4.0"
game = ["25c710534b58"]
needs = ["machines/{MESH_NAME}"]
"""
    modified = crusher_toml
    for file, find, replacement in edits:
        text = crusher_toml if file.startswith("machines/") else portuguese
        if text.count(find) != 1:
            raise ValueError(f"Expected exactly one match in {file}: {find}")
        if file.startswith("machines/"):
            modified = modified.replace(find, replacement)
        manifest += f"\n[[site_edit]]\nfile = \"{file}\"\nfind = '{find}'\nreplace = '{replacement}'\n"

    initial, result = tomllib.loads(crusher_toml), tomllib.loads(modified)
    expected_mesh = initial["mesh"].copy()
    expected_mesh["file"] = MESH_NAME
    assert result == {**initial, "mesh": expected_mesh}
    assert result["frame"]["eye"] == [0.0, 1.04, 5.30]
    return manifest


def install(game, archive_reader, benson_mesh, mods_dir):
    sdk = run_path(str(archive_reader))
    archive = str(game / "data.pack")
    index = sdk["read_index"](archive)
    crusher = sdk["read_file"](archive, index["machines/wheeled_crusher.mesh"])
    crusher_toml = sdk["read_file"](archive, index["machines/wheeled_crusher.toml"]).decode()
    portuguese = sdk["read_file"](archive, index["lang/pt-br.toml"]).decode()
    manifest = build_manifest(crusher_toml, portuguese)
    model = build_mesh(crusher, benson_mesh.read_bytes())

    target = mods_dir / MOD_ID
    if target.exists():
        raise FileExistsError(f"Package already installed: {target}")
    stage = mods_dir / f".{MOD_ID}-{uuid4().hex}"
    stage.mkdir()
    try:
        machines = stage / "override" / "machines"
        machines.mkdir(parents=True)
        (machines / MESH_NAME).write_bytes(model)
        (stage / "mod.toml").write_text(manifest, encoding="utf-8")
        stage.rename(target)
    finally:
        if stage.exists():
            rmtree(stage)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, type=Path)
    parser.add_argument("--archive-reader", required=True, type=Path)
    parser.add_argument("--benson-mesh", required=True, type=Path)
    parser.add_argument("--mods-dir", type=Path)
    args = parser.parse_args()
    try:
        mods_dir = (args.mods_dir or args.game / "mods").resolve(strict=True)
        print(install(args.game, args.archive_reader, args.benson_mesh, mods_dir))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
