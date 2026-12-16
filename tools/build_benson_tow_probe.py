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
WHEEL_NODES = {
    "wheel_ml": "wheel_fl",
    "wheel_mr": "wheel_fr",
    "wheel_rl": "wheel_rl",
    "wheel_rr": "wheel_rr",
}
BODY_PARTS = {"bed", "tailgate", "gate_arms", "apron", "axle_m", "axle_r", "beam_l", "beam_r"}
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


def build_mesh(crusher, long_hood):
    stock_parts, stock_ranges, stock_vertices, stock_indices = mesh_sections(crusher)
    donor_parts, donor_ranges, donor_vertices, donor_indices = mesh_sections(long_hood)
    if part_name(stock_parts[0]) != "body" or part_name(donor_parts[0]) != "body":
        raise ValueError("Unexpected crusher or Long Hood body layout")
    stock_nodes = {part_name(part): index for index, part in enumerate(stock_parts)}
    donor_nodes = {part_name(part): part for part in donor_parts}
    mid, rear = (donor_nodes[name] for name in ("axle_m", "axle_r"))
    axle_center = (mid[4] + rear[4]) / 2
    z_scale = 1.56 / (mid[4] - rear[4])
    wheel_scale = 0.672 / 0.52
    body_scale = (2.00 / 1.86, wheel_scale, z_scale)
    body_offset = (0, 0.672 - mid[3] * wheel_scale, -axle_center * z_scale)
    output_parts = stock_parts.copy()
    moving_nodes = {}
    for name in ("bed", "tailgate"):
        part = donor_nodes[name]
        node_id = len(output_parts)
        parent = 0 if name == "bed" else moving_nodes["bed"]
        position = tuple(p * scale for p, scale in zip(part[2:5], body_scale))
        if name == "bed":
            position = tuple(p + offset for p, offset in zip(position, body_offset))
        output_parts.append((part[0], parent, *position, *part[5:]))
        moving_nodes[name] = node_id
    ranges = []
    vertices = bytearray()
    indices = bytearray()

    def copy_mesh_range(row, part_id, slot, source_vertices, source_indices, origin,
                        selected=None, colour=None, scale=(1, 1, 1)):
        _, _, start, count, base = row
        source = selected if selected is not None else struct.unpack_from(f"<{count}I", source_indices, start * 4)
        count = len(source)
        unique = {index: i for i, index in enumerate(dict.fromkeys(source))}
        ranges.append((part_id, slot, len(indices) // 4, count, len(vertices) // VERTEX.size))
        for i in unique:
            x, y, z, nx, ny, nz, r, g, b, alpha = VERTEX.unpack_from(source_vertices, (base + i) * VERTEX.size)
            if colour is not None:
                r, g, b = colour
            sx, sy, sz = scale
            nx, ny, nz = nx / sx, ny / sy, nz / sz
            length = math.hypot(nx, ny, nz) or 1.0
            vertices.extend(VERTEX.pack(x * sx + origin[0], y * sy + origin[1], z * sz + origin[2],
                                        nx / length, ny / length, nz / length, r, g, b, alpha))
        for i in source:
            indices.extend(struct.pack("<I", unique[i]))

    # The crusher rig animates all four donor dual-wheel meshes as physical wheels.
    used_parts = set()
    rear_triangles = 0
    for row in donor_ranges:
        owner, _, start, count, base = row
        part = donor_parts[owner]
        name = part_name(part)
        if name in WHEEL_NODES:
            copy_mesh_range(row, stock_nodes[WHEEL_NODES[name]], 10, donor_vertices, donor_indices,
                            (0, 0, 0), scale=(body_scale[0], wheel_scale, wheel_scale))
            used_parts.add(name)
        elif name in BODY_PARTS:
            position = [0.0, 0.0, 0.0]
            target = 0
            # The selected Long Hood parts and their parents have neutral rest rotations.
            while True:
                if part[5:] != (0.0, 0.0, 0.0, 1.0):
                    raise ValueError(f"Unexpected rest rotation for {name}")
                pivot = part_name(part)
                if pivot in moving_nodes:
                    target = moving_nodes[pivot]
                    break
                position = [a + b for a, b in zip(position, part[2:5])]
                if part[1] == -1:
                    break
                part = donor_parts[part[1]]
            origin = tuple(p * scale for p, scale in zip(position, body_scale))
            if target == 0:
                origin = tuple(p + offset for p, offset in zip(origin, body_offset))
            copy_mesh_range(row, target, 10, donor_vertices, donor_indices, origin, scale=body_scale)
            used_parts.add(name)
        elif owner == 0:
            raw = struct.unpack_from(f"<{count}I", donor_indices, start * 4)
            positions = {i: VERTEX.unpack_from(donor_vertices, (base + i) * VERTEX.size)[:3]
                         for i in set(raw)}
            faces = [raw[i:i + 3] for i in range(0, count, 3)]
            # Keep the rear rails, fenders, mudflaps and lamps. Omit the center rear hitch.
            selected = [
                index for group, ((x0, x1), (_, y1), (z0, z1)) in components(faces, positions)
                if z1 <= -1.4 and y1 < 1.5
                and not (-0.30 <= x0 <= x1 <= 0.30 and z0 < -6.18)
                for face in group for index in face
            ]
            if selected:
                rear_triangles += len(selected) // 3
                copy_mesh_range(row, 0, 10, donor_vertices, donor_indices, body_offset,
                                selected=selected, scale=body_scale)
    if used_parts != BODY_PARTS | WHEEL_NODES.keys() or rear_triangles < 4000:
        raise ValueError("Incomplete Long Hood bed, tandem or rear geometry")

    drawbar_triangles = 0
    eye_triangles = 0
    for row in stock_ranges:
        owner, slot, start, count, base = row
        if part_name(stock_parts[owner]) == "jack_leg":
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
        struct.pack("<4s5I", b"DIGM", 2, len(output_parts), len(ranges),
                    len(vertices) // VERTEX.size, len(indices) // 4),
        *(PART.pack(*part) for part in output_parts),
        *(RANGE.pack(*row) for row in ranges), vertices, indices,
    ))


def build_manifest(crusher_toml, portuguese):
    edits = [
        ("machines/wheeled_crusher.toml", 'file = "wheeled_crusher.mesh"', f'file = "{MESH_NAME}"'),
        ("lang/pt-BR.toml", 'to = "Britador sobre rodas"', 'to = "Benson - Teste de reboque"'),
    ]
    manifest = f"""name = "Benson - Teste de reboque"
version = "0.6.0"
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


def install(game, archive_reader, long_hood_mesh, mods_dir):
    sdk = run_path(str(archive_reader))
    archive = str(game / "data.pack")
    index = sdk["read_index"](archive)
    crusher = sdk["read_file"](archive, index["machines/wheeled_crusher.mesh"])
    crusher_toml = sdk["read_file"](archive, index["machines/wheeled_crusher.toml"]).decode()
    portuguese = sdk["read_file"](archive, index["lang/pt-br.toml"]).decode()
    manifest = build_manifest(crusher_toml, portuguese)
    model = build_mesh(crusher, long_hood_mesh.read_bytes())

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
    parser.add_argument("--long-hood-mesh", required=True, type=Path)
    parser.add_argument("--mods-dir", type=Path)
    args = parser.parse_args()
    try:
        mods_dir = (args.mods_dir or args.game / "mods").resolve(strict=True)
        print(install(args.game, args.archive_reader, args.long_hood_mesh, mods_dir))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
