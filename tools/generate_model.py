"""Generate an original Y-up, +Z-forward dump trailer blockout based on the GD4-20HS layout."""

import argparse
import struct
from math import cos, sin, sqrt, tau
from pathlib import Path


class Obj:
    def __init__(self, stream):
        self.stream = stream
        self.vertex_count = 0

    def object(self, name, origin):
        self.stream.write(f"o {name}\n")

    def mesh(self, vertices, faces, material=None):
        for x, y, z in vertices:
            self.stream.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
        for face in faces:
            indices = " ".join(str(self.vertex_count + i + 1) for i in face)
            self.stream.write(f"f {indices}\n")
        self.vertex_count += len(vertices)

class NativeMesh:
    def __init__(self, stream):
        self.stream = stream
        self.parts = []
        self.ranges = []
        self.vertices = bytearray()
        self.indices = bytearray()

    def object(self, name, origin):
        self.parts.append((name, origin))

    def mesh(self, vertices, faces, material=None):
        name, origin = self.parts[-1]
        slot, color = material or {
            "chassis": (10, (32, 33, 35)),
            "frame": (10, (32, 33, 35)),
            "axle_front": (10, (32, 33, 35)),
            "axle_rear": (10, (32, 33, 35)),
            "jack_leg": (10, (32, 33, 35)),
            "bed": (0, (255, 255, 255)),
            "tailgate": (0, (255, 255, 255)),
        }.get(name, (2, (51, 51, 51)))
        part = len(self.parts) - 1
        index_start = len(self.indices) // 4
        vertex_start = len(self.vertices) // 28
        if self.ranges and self.ranges[-1][:2] == (part, slot):
            _, _, index_start, _, vertex_start = self.ranges.pop()
        for face in faces:
            points = [vertices[index] for index in face]
            a = [b - a for a, b in zip(points[0], points[1])]
            b = [b - a for a, b in zip(points[0], points[2])]
            normal = (a[1] * b[2] - a[2] * b[1],
                      a[2] * b[0] - a[0] * b[2],
                      a[0] * b[1] - a[1] * b[0])
            length = sqrt(sum(axis * axis for axis in normal))
            unit_normal = tuple(axis / length for axis in normal)
            first = len(self.vertices) // 28 - vertex_start
            for point in points:
                local = tuple(value - offset for value, offset in zip(point, origin))
                self.vertices += struct.pack("<6f4B", *local, *unit_normal, *color, 255)
            for i in range(1, len(points) - 1):
                self.indices += struct.pack("<3I", first, first + i, first + i + 1)
        count = len(self.indices) // 4 - index_start
        self.ranges.append((part, slot, index_start, count, vertex_start))

    def finish(self):
        self.stream.write(struct.pack(
            "<4s5I", b"DIGM", 4, len(self.parts), len(self.ranges),
            len(self.vertices) // 28, len(self.indices) // 4,
        ))
        # Each part is a root; the game rig will bind it to a body or wheel.
        for name, origin in self.parts:
            self.stream.write(struct.pack("<32si7f", name.encode("ascii"), -1, *origin, 0, 0, 0, 1))
        for mesh_range in self.ranges:
            self.stream.write(struct.pack("<5I", *mesh_range))
        self.stream.write(self.vertices)
        self.stream.write(self.indices)
        self.stream.write(struct.pack("<I32s", 1, b"bed"))
        paint_areas = [0 if slot == 0 else -1 for _, slot, _, _, _ in self.ranges]
        self.stream.write(struct.pack(f"<{len(paint_areas)}i", *paint_areas))

def box(obj, center, half, *, lean=0.0, skew=0.0, material=None):
    x, y, z = center
    dx, dy, dz = half
    corners = [
        (x - dx, y - dy, z - dz), (x + dx, y - dy, z - dz),
        (x + dx, y + dy, z - dz), (x - dx, y + dy, z - dz),
        (x - dx, y - dy, z + dz), (x + dx, y - dy, z + dz),
        (x + dx, y + dy, z + dz), (x - dx, y + dy, z + dz),
    ]
    corners = [(cx + lean * (cy - y) + skew * (cz - z), cy, cz)
               for cx, cy, cz in corners]
    obj.mesh(corners, [
        (3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ], material)

def wheel(obj, x, z, *, hub_y=0.43, radius=0.43):
    segments = 12
    radial_scale = radius / 0.43

    def rings(profile, colours):
        vertices = [
            (x + side, hub_y + ring_radius * radial_scale * cos(tau * i / segments),
             z + ring_radius * radial_scale * sin(tau * i / segments))
            for side, ring_radius in profile
            for i in range(segments)
        ]
        for band, colour in enumerate(colours):
            start = band * segments
            faces = []
            for i in range(segments):
                following = (i + 1) % segments
                faces.append((start + i, start + following,
                              start + segments + following, start + segments + i))
            obj.mesh(vertices, faces, (10, colour))
        last = (len(profile) - 1) * segments
        caps = [tuple(reversed(range(segments))), tuple(range(last, last + segments))]
        obj.mesh(vertices, caps, (10, colours[-1]))

    sidewall = (39, 39, 48)
    groove = (16, 16, 18)
    tread = (60, 61, 64)
    steel = (91, 94, 101)
    hub = (165, 32, 27)
    rings(((-0.194, 0.23), (-0.20, 0.36), (-0.14, 0.412),
           (0.14, 0.412), (0.20, 0.36), (0.194, 0.23)),
          (sidewall, sidewall, groove, sidewall, sidewall))
    rings(((-0.206, 0.17), (-0.202, 0.22), (0.202, 0.22), (0.206, 0.17)),
          (steel, groove, steel))
    rings(((-0.226, 0.073), (-0.214, 0.09), (0.214, 0.09), (0.226, 0.073)),
          (hub, hub, hub))

    # Twelve pairs of staggered blocks bridge the centre of the running band.
    vertices = []
    faces = []
    block_faces = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                   (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    for i in range(segments):
        for side in (-1, 1):
            angle = tau * (i + 0.16 * side) / segments
            first = len(vertices)
            for tangent in (-0.054, 0.054):
                for across, block_radius in ((-0.068, 0.394), (0.068, 0.394),
                                       (0.068, 0.426), (-0.068, 0.426)):
                    offset = tangent + side * 0.30 * across
                    vertices.append((x + 0.073 * side + across,
                                     hub_y + block_radius * radial_scale * cos(angle) - offset * sin(angle),
                                     z + block_radius * radial_scale * sin(angle) + offset * cos(angle)))
            faces.extend(tuple(first + v for v in face) for face in block_faces)
    obj.mesh(vertices, faces, (10, tread))


def build(stream):
    build_geometry(Obj(stream))


def axle_beam(obj, z):
    box(obj, (0.0, 0.43, z), (0.875, 0.052, 0.055))
    for x in (-0.47, 0.47):
        box(obj, (x, 0.52, z), (0.07, 0.09, 0.07))


def build_geometry(obj, *, stock=False):
    obj.object("frame" if stock else "chassis", (0.0, 0.0, 0.0))
    for x in (-0.47, 0.47):
        box(obj, (x, 0.72, 0.30), (0.08, 0.10, 2.05))
    for z in (-0.50, 0.50):
        box(obj, (0.0, 0.72, z), (0.55, 0.08, 0.08))
    # The A-frame drawbar narrows toward the stock coupling eye.
    for side in (-1, 1):
        box(obj, (side * 0.25, 0.62, 3.10), (0.06, 0.06, 0.90), skew=-side * 0.24)
    box(obj, (0.0, 0.55, 4.05), (0.12, 0.04, 0.12))
    if stock:
        for z in (0.50, -0.50):
            axle_beam(obj, z)
        obj.object("jack_leg", (0.0, 0.33, 3.55))
    box(obj, (0.0, 0.32, 3.55), (0.07, 0.23, 0.07))

    obj.object("bed", (0.0, 0.86, -1.70))
    # Translate the GD4-20HS I3D orange, dark steel and scratched metal to DIGM RGB.
    bed_orange = (0, (255, 174, 93))
    worn_steel = (10, (108, 105, 96))
    box(obj, (0.0, 0.90, 0.45), (1.05, 0.02, 2.10), material=worn_steel)
    # Flared side sheets and rolled top rails, without textured rivets or decals.
    for side in (-1, 1):
        box(obj, (side * 1.0, 1.22, 0.45), (0.025, 0.30, 2.10), lean=side * 0.13)
        box(obj, (side * 1.04, 1.51, 0.45), (0.035, 0.025, 2.10), material=bed_orange)
        for rib_z in (-1.0, 0.2, 1.4):
            box(obj, (side * 1.028, 1.22, rib_z), (0.018, 0.27, 0.028),
                lean=side * 0.13, material=bed_orange)
    box(obj, (0.0, 1.22, 2.53), (1.01, 0.30, 0.02))

    obj.object("tailgate", (0.0, 1.54, -1.69))
    box(obj, (0.0, 1.22, -1.69), (1.05, 0.30, 0.02))
    box(obj, (0.0, 0.91, -1.70), (1.04, 0.025, 0.035), material=worn_steel)
    for x in (-0.91, 0.91):
        box(obj, (x, 0.98, -1.725), (0.065, 0.025, 0.008), material=(10, (191, 32, 25)))

    for axle, z in (("front", 0.50), ("rear", -0.50)):
        if not stock:
            obj.object(f"axle_{axle}", (0.0, 0.43, z))
            axle_beam(obj, z)
        for side, x in (("left", 0.875), ("right", -0.875)):
            name = f"wheel_{axle[0]}{side[0]}" if stock else f"wheel_{axle}_{side}"
            obj.object(name, (x, 0.43, z))
            wheel(obj, x, z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="path for a new .obj or .mesh file")
    args = parser.parse_args()
    extension = args.output.suffix.lower()
    if extension not in {".obj", ".mesh"}:
        parser.error("output must end in .obj or .mesh")
    try:
        if extension == ".mesh":
            with args.output.open("xb") as stream:
                mesh = NativeMesh(stream)
                build_geometry(mesh)
                mesh.finish()
        else:
            with args.output.open("x", encoding="ascii", newline="\n") as stream:
                build(stream)
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
