"""Build the local Benson conversion from the player's game and I3D archive."""

from collections import defaultdict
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


FIFTH_WHEEL_Z = -2.05
TRAILER_SHIFT = (0.0, -0.10, -6.59)
TRAILER_ORIGIN = (0.0, 0.0, -6.59)
BED_ORIGIN = (0.0, 1.17, -12.86)
GATE_ORIGIN = (0.0, 3.73, -13.20)
REAR_MODULE_OFFSET = (0.0, 0.0, -8.44)
HOIST_BASE = (0.0, 1.09, -2.33)
HOIST_END = (0.0, 3.28, -0.94)
BARREL_LENGTH = 1.66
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


def components(faces, positions):
    points = {i: tuple(round(v, 4) for v in positions[i])
              for i in {index for face in faces for index in face}}
    parents = {}

    def root(point):
        parents.setdefault(point, point)
        while point != parents[point]:
            parents[point] = parents[parents[point]]
            point = parents[point]
        return point

    for face in faces:
        first = root(points[face[0]])
        for index in face[1:]:
            other = root(points[index])
            if other != first:
                parents[other] = first
    groups = defaultdict(list)
    for face in faces:
        groups[root(points[face[0]])].append(face)
    for group in groups.values():
        bounds = tuple((min(col), max(col))
                       for col in zip(*(positions[i] for face in group for i in face)))
        yield group, bounds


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

    def copy_part(part, *, offset=(0.0, 0.0, 0.0), keep_component=None, keep_face=None):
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
            if keep_component is not None:
                faces = [raw[i:i + 3] for i in range(0, len(raw), 3)]
                positions = {i: fields[0] for i, fields in geometry.items()}
                raw = [v for group, bounds in components(faces, positions)
                       if keep_component(group, bounds) for face in group for v in face]
            if keep_face is not None:
                faces = [raw[i:i + 3] for i in range(0, len(raw), 3)]
                raw = [i for face in faces if keep_face([geometry[j][0] for j in face]) for i in face]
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

    def keep_body(group, bounds):
        (x0, x1), (y0, y1), (z0, z1) = bounds
        return not (x0 * x1 > 0 and min(abs(x0), abs(x1)) >= 0.50
                    and max(abs(x0), abs(x1)) <= 0.90 and 0.98 < y0 < 1.10
                    and 1.40 < y1 < 1.51 and -4.30 < z0 < -4.15 and -3.90 < z1 < -3.76)

    mesh.object("tractor", (0.0, 0.0, 0.0))
    copy_part("body", keep_component=keep_body)
    for name in names:
        if name in {"cabin", "wiper_l", "wiper_r", "axle_m",
                    "wheel_ml", "wheel_mr"} or name.startswith("cab_"):
            copy_part(name)
    box(mesh, (0.0, 1.08, FIFTH_WHEEL_Z), (0.58, 0.08, 0.37), material=(10, (83, 86, 89)))
    mesh.object("cab_seat", transform(world(names.index("cab_seat")), (0.0, 0.0, 0.0)))
    for name, source in (("axle_tractor_front", "axle_f"), ("wheel_tractor_front_r", "wheel_fr"),
                         ("wheel_tractor_front_l", "wheel_fl"), ("axle_tractor_rear", "axle_r"),
                         ("wheel_tractor_rear_r", "wheel_rr"), ("wheel_tractor_rear_l", "wheel_rl")):
        mesh.object(name, transform(world(names.index(source)), (0.0, 0.0, 0.0)))
        copy_part(source)

    def rear_clip(points):
        return all(z <= -1.15 and y <= 1.48 for _, y, z in points)

    # Keep the stock rear carrier, wheel arches and bumper together.
    mesh.object("hooklift_rear_module", TRAILER_ORIGIN)
    triangles = copy_part("body", offset=REAR_MODULE_OFFSET,
                          keep_component=keep_body, keep_face=rear_clip)
    if triangles < 3000:
        raise ValueError("Hooklift rear carrier geometry is incomplete")
    for name in ("link_m_bogie_l", "link_m_bogie_r", "link_r_bogie_l", "link_r_bogie_r"):
        copy_part(name, offset=REAR_MODULE_OFFSET)

    for axle, stock_axle in (("mid", "m"), ("rear", "r")):
        for name, donor in ((f"axle_{axle}", f"axle_{stock_axle}"),
                            (f"wheel_{axle}_r", f"wheel_{stock_axle}r"),
                            (f"wheel_{axle}_l", f"wheel_{stock_axle}l")):
            pivot = transform(world(names.index(donor)), (0.0, 0.0, 0.0))
            mesh.object(name, tuple(a + b for a, b in zip(pivot, REAR_MODULE_OFFSET)))
            copy_part(donor, offset=REAR_MODULE_OFFSET)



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
        ("trailer_frame", TRAILER_ORIGIN, (5, 9)),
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
                    faces = [
                        face for group, (_, (y0, y1), (z0, z1)) in components(faces, positions)
                        if not (
                            (0.78 < z0 - TRAILER_SHIFT[2] and z1 - TRAILER_SHIFT[2] < 2.03
                             and y0 < 0.68 and y1 < 1.25)
                            or (z1 - TRAILER_SHIFT[2] < -5.15 and y1 < 0.81)
                        )
                        for face in group
                        if not all(positions[i][2] < -9.55 and positions[i][1] < 1.06 for i in face)
                    ]
                vertices = {index: i for i, index in enumerate(dict.fromkeys(index for face in faces for index in face))}
                colour = colours.get(material, (123, 127, 129))
                entries = ((positions[i], normals[i], colour) for i in vertices)
                emit(mesh, 0 if material == 14 else 10, entries,
                     (vertices[i] for face in faces for i in face))



def add_hoist(mesh):
    dark = (10, (46, 48, 49))
    chrome = (10, (172, 180, 186))

    def cylinder(name, pivot, radius, length, material):
        mesh.object(name, pivot)
        segments = 12
        vertices = [(pivot[0] + radius * math.cos(math.tau * i / segments),
                     pivot[1] + radius * math.sin(math.tau * i / segments),
                     pivot[2] + distance)
                    for distance in (0.0, length) for i in range(segments)]
        faces = [tuple(reversed(range(segments))), tuple(range(segments, 2 * segments))]
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((i, j, segments + j, segments + i))
        mesh.mesh(vertices, faces, material)

    mesh.object("hoist_base", HOIST_BASE)
    box(mesh, HOIST_BASE, (0.17, 0.11, 0.12), material=dark)
    mesh.object("hoist_end", HOIST_END)
    box(mesh, HOIST_END, (0.13, 0.09, 0.09), material=dark)
    cylinder("hoist_barrel", HOIST_BASE, 0.107, BARREL_LENGTH, dark)
    cylinder("hoist_shaft", HOIST_END, 0.065, 1.18, chrome)


def compact_ranges(mesh):
    """Merge byte-identical vertices within each part and material range."""
    vertices = bytearray()
    indices = bytearray()
    ranges = []
    for part, slot, start, count, base in mesh.ranges:
        new_start = len(indices) // 4
        new_base = len(vertices) // VERTEX.size
        unique = {}
        old_index_to_new = {}
        for (index,) in struct.iter_unpack("<I", mesh.indices[start * 4:(start + count) * 4]):
            if index not in old_index_to_new:
                offset = (base + index) * VERTEX.size
                vertex = bytes(mesh.vertices[offset:offset + VERTEX.size])
                if vertex not in unique:
                    unique[vertex] = len(unique)
                    vertices.extend(vertex)
                old_index_to_new[index] = unique[vertex]
            indices.extend(struct.pack("<I", old_index_to_new[index]))
        ranges.append((part, slot, new_start, count, new_base))
    mesh.vertices, mesh.indices, mesh.ranges = vertices, indices, ranges


def build_reference_model(stream, game, archive_reader, archive, reader_dir):
    mesh = NativeMesh(io.BytesIO())
    add_hooklift(mesh, load_hooklift(game, archive_reader))
    add_benson(mesh, *read_benson(archive, reader_dir))
    add_hoist(mesh)
    compact_ranges(mesh)
    mesh.finish()
    data = bytearray(mesh.stream.getvalue())
    indices = {name: i for i, (name, _) in enumerate(mesh.parts)}
    for child, parent in (("hoist_base", "trailer_frame"), ("hoist_end", "bed")):
        index, parent_index = indices[child], indices[parent]
        local = tuple(a - b for a, b in zip(mesh.parts[index][1], mesh.parts[parent_index][1]))
        struct.pack_into("<i3f", data, 24 + index * PART.size + 32, parent_index, *local)
    stream.write(data)
