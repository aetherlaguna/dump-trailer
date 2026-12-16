"""Build the local Benson conversion from the player's game and I3D archive."""

import contextlib
import inspect
import io
import math
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from runpy import run_path
from types import ModuleType
from zipfile import ZipFile

from generate_model import NativeMesh, box


FIFTH_WHEEL_Z = -2.45
TRAILER_SHIFT = (0.0, -0.10, -6.99)
TRAILER_ORIGIN = (0.0, 0.0, -6.99)
BED_ORIGIN = (0.0, 1.17, -13.26)
GATE_ORIGIN = (0.0, 3.73, -13.60)
TRAILER_AXLES = (-9.71, -10.99)
AXLES = (("tractor_front", 0), ("tractor_rear", 0), ("mid", 1), ("rear", 1))
IDENTITY = tuple(tuple(float(i == j) for j in range(4)) for i in range(4))
VERTEX = struct.Struct("<6f4B")
PART = struct.Struct("<32si7f")
RANGE = struct.Struct("<5I")


def mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)) for i in range(4))


def transform(matrix, vector, position=True):
    return tuple(sum(row[i] * vector[i] for i in range(3)) + (row[3] if position else 0)
                 for row in matrix[:3])


def local_matrix(node):
    a, b, c = map(math.radians, map(float, node.get("rotation", "0 0 0").split()))
    x, y, z = map(float, node.get("translation", "0 0 0").split())
    sx, sy, sz = map(float, node.get("scale", "1 1 1").split())
    ca, cb, cc = map(math.cos, (a, b, c))
    sa, sb, sc = map(math.sin, (a, b, c))
    return (
        (cc * cb * sx, (cc * sb * sa - sc * ca) * sy, (cc * sb * ca + sc * sa) * sz, x),
        (sc * cb * sx, (sc * sb * sa + cc * ca) * sy, (sc * sb * ca - cc * sa) * sz, y),
        (-sb * sx, cb * sa * sy, cb * ca * sz, z),
        (0, 0, 0, 1),
    )


def part_matrix(pivot, q):
    x, y, z, w = q
    a, b, c = pivot
    return (
        (1 - 2 * (y*y + z*z), 2 * (x*y - w*z), 2 * (x*z + w*y), a),
        (2 * (x*y + w*z), 1 - 2 * (x*x + z*z), 2 * (y*z - w*x), b),
        (2 * (x*z - w*y), 2 * (y*z + w*x), 1 - 2 * (x*x + y*y), c),
        (0, 0, 0, 1),
    )


def emit(mesh, slot, entries, indices):
    start = len(mesh.indices) // 4
    base = len(mesh.vertices) // VERTEX.size
    part = len(mesh.parts) - 1
    pivot = mesh.parts[-1][1]
    if mesh.ranges and mesh.ranges[-1][:2] == (part, slot):
        _, _, start, _, base = mesh.ranges.pop()
    first = len(mesh.vertices) // VERTEX.size - base
    for position, normal, colour in entries:
        coordinates = tuple(a - b for a, b in zip(position, pivot))
        mesh.vertices += VERTEX.pack(*coordinates, *normal, *colour, 255)
    for index in indices:
        mesh.indices += struct.pack("<I", first + index)
    mesh.ranges.append((part, slot, start, len(mesh.indices) // 4 - start, base))


def load_hooklift(game, archive_reader):
    sdk = run_path(str(archive_reader))
    pack = str(game / "data.pack")
    index = sdk["read_index"](pack)
    return sdk["read_file"](pack, index["machines/hooklift.mesh"])


def add_hooklift(mesh, data):
    magic, version, parts_count, ranges_count, vertices_count, indices_count = struct.unpack_from("<4s5I", data)
    if (magic, version) != (b"DIGM", 2):
        raise ValueError("Expected the stock DIGM v2 hooklift mesh")
    parts = [PART.unpack_from(data, 24 + i * PART.size) for i in range(parts_count)]
    names = [part[0].rstrip(b"\0").decode("ascii") for part in parts]
    matrices = {}

    def world(index):
        if index not in matrices:
            _, parent, x, y, z, *quaternion = parts[index]
            matrix = part_matrix((x, y, z), quaternion)
            matrices[index] = mul(world(parent), matrix) if parent >= 0 else matrix
        return matrices[index]

    table = 24 + parts_count * PART.size
    vertices = table + ranges_count * RANGE.size
    indices = vertices + vertices_count * VERTEX.size
    ranges = [RANGE.unpack_from(data, table + i * RANGE.size) for i in range(ranges_count)]

    def copy_part(part, *, offset=(0.0, 0.0, 0.0), keep_face=None):
        copied = 0
        index = names.index(part)
        matrix = world(index)
        for owner, slot, start, count, base in ranges:
            if owner != index:
                continue
            raw = struct.unpack_from(f"<{count}I", data, indices + start * 4)
            geometry = {}
            for vertex in dict.fromkeys(raw):
                fields = VERTEX.unpack_from(data, vertices + (base + vertex) * VERTEX.size)
                geometry[vertex] = (transform(matrix, fields[:3]),
                                    transform(matrix, fields[3:6], False), fields[6:9])
            if keep_face is not None:
                raw = [vertex for start in range(0, len(raw), 3)
                       if keep_face([geometry[v][0] for v in raw[start:start + 3]])
                       for vertex in raw[start:start + 3]]
            if not raw:
                continue
            mapping = {vertex: i for i, vertex in enumerate(dict.fromkeys(raw))}
            entries = []
            for vertex in mapping:
                point, normal, colour = geometry[vertex]
                shifted = tuple(a + b for a, b in zip(point, offset))
                entries.append((shifted, normal, colour))
            emit(mesh, slot, entries, (mapping[index] for index in raw))
            copied += len(raw) // 3
        return copied

    mesh.object("tractor", (0.0, 0.0, 0.0))
    for name in names:
        if name in {"body", "cabin", "wiper_l", "wiper_r", "axle_m",
                    "wheel_ml", "wheel_mr", "lock"} or name.startswith("cab_"):
            copy_part(name)
    box(mesh, (0.0, 1.08, FIFTH_WHEEL_Z), (0.58, 0.08, 0.37), material=(10, (83, 86, 89)))
    mesh.object("cab_seat", transform(world(names.index("cab_seat")), (0.0, 0.0, 0.0)))
    for name, source in (("axle_tractor_front", "axle_f"), ("wheel_tractor_front_r", "wheel_fr"),
                         ("wheel_tractor_front_l", "wheel_fl"), ("axle_tractor_rear", "axle_r"),
                         ("wheel_tractor_rear_r", "wheel_rr"), ("wheel_tractor_rear_l", "wheel_rl")):
        mesh.object(name, transform(world(names.index(source)), (0.0, 0.0, 0.0)))
        copy_part(source)

    for axle, stock_axle, z in zip(("mid", "rear"), ("m", "r"), TRAILER_AXLES, strict=True):
        donor_axle = transform(world(names.index(f"axle_{stock_axle}")), (0.0, 0.0, 0.0))
        donor_z = donor_axle[2]
        offset = (0.0, 0.54 - donor_axle[1], z - donor_z)
        mesh.object(f"axle_{axle}", (0.0, 0.54, z))
        copy_part(f"axle_{stock_axle}", offset=offset)
        for side, x in (("r", -1.03), ("l", 1.03)):
            mesh.object(f"wheel_{axle}_{side}", (x, 0.54, z))
            copy_part(f"wheel_{stock_axle}{side}", offset=offset)
        mesh.object(f"fender_{axle}", (0.0, 0.54, z))

        def keep_fender(points):
            return (
                all(0.76 <= abs(x) <= 1.55 and 0.64 <= y <= 1.39
                    and abs(pz - donor_z) <= 0.76 for x, y, pz in points)
                and all(p[0] * points[0][0] > 0 for p in points)
            )

        if not copy_part("body", offset=offset, keep_face=keep_fender):
            raise ValueError(f"Stock fender geometry missing on {axle}")


def read_benson(archive, reader_dir):
    package = ModuleType("_benson_i3d_reader")
    package.__path__ = [str(reader_dir)]
    sys.modules[package.__name__] = package
    from _benson_i3d_reader import shapes_entity, shapes_reader

    # This Benson file has one common subset prefix, not one per material.
    parser = inspect.getsource(shapes_entity.parse_shape_entity)
    old = "for _ in range(num_subsets):\n        if file_version >= 9:"
    if parser.count(old) != 1:
        raise ValueError("Unsupported I3D reader version")
    parser = parser.replace(old, "for subset_index in range(num_subsets):\n        if file_version >= 9 and subset_index == 0:")
    exec(parser, vars(shapes_entity))
    shapes_reader.parse_shape_entity = shapes_entity.parse_shape_entity
    with ZipFile(archive) as zip_file:
        scene = ET.fromstring(zip_file.read("i3d/Benson.i3d")).find("Scene")
        data = zip_file.read("i3d/Benson.i3d.shapes")
    with contextlib.redirect_stdout(io.StringIO()):
        shapes = shapes_reader._parse_stream(io.BytesIO(data))
    return scene, shapes


def add_benson(mesh, scene, shapes):
    colours = {
        6: (47, 49, 51), 7: (157, 161, 164), 13: (183, 185, 188),
        14: (255, 255, 255), 17: (36, 37, 39), 18: (145, 148, 151),
        20: (47, 49, 51), 28: (175, 27, 23), 29: (190, 187, 166),
        30: (189, 186, 165),
    }
    nodes = {}

    def gather(node, parent):
        matrix = mul(parent, local_matrix(node))
        if node.get("shapeId"):
            nodes.setdefault(int(node.get("shapeId")), (node, matrix))
        for child in node:
            gather(child, matrix)

    gather(scene, IDENTITY)
    for part_name, pivot, ids in (
        ("trailer_frame", TRAILER_ORIGIN, (5, 6, 9)),
        ("bed", BED_ORIGIN, (17, 34, 37, 38)),
        ("tailgate", GATE_ORIGIN, (50, 51, 52)),
    ):
        mesh.object(part_name, pivot)
        for shape_id in ids:
            node, matrix = nodes[shape_id]
            shape = shapes[shape_id]
            materials = [int(value) for value in node.get("materialIds").split(",")]
            positions = [tuple(a + b for a, b in zip(transform(matrix, point), TRAILER_SHIFT))
                         for point in shape.positions]
            if max(abs(value) for point in positions for value in point) > 40:
                raise ValueError(f"I3D shape {shape_id} has invalid transformed positions")
            normals = []
            for normal in shape.normals:
                result = transform(matrix, normal, False)
                length = math.hypot(*result)
                normals.append(tuple(component / length for component in result) if length else (0, 1, 0))
            for material, subset in zip(materials, shape.subsets, strict=True):
                if subset.first_index + subset.num_indices > len(shape.triangles) * 3:
                    raise ValueError(f"I3D subset {shape_id} exceeds its index buffer")
                faces = shape.triangles[subset.first_index // 3:(subset.first_index + subset.num_indices) // 3]
                if shape_id == 5:
                    # Remove the landing gear that is baked into the Benson frame.
                    faces = [
                        face for face in faces
                        if not all(abs(x) > 0.25 and y < 1.0 and -5.76 < z < -4.65
                                   for x, y, z in (positions[i] for i in face))
                    ]
                vertices = {index: i for i, index in enumerate(dict.fromkeys(index for face in faces for index in face))}
                colour = colours.get(material, (123, 127, 129))
                entries = ((positions[i], normals[i], colour) for i in vertices)
                emit(mesh, 0 if material == 14 else 10, entries,
                     (vertices[i] for face in faces for i in face))



def build_reference_model(stream, game, archive_reader, archive, reader_dir):
    mesh = NativeMesh(stream)
    add_hooklift(mesh, load_hooklift(game, archive_reader))
    add_benson(mesh, *read_benson(archive, reader_dir))
    mesh.finish()
