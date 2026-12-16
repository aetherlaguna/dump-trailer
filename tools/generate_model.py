"""Generate an original Y-up, +Z-forward dump trailer blockout as an OBJ."""

import argparse
from math import cos, sin, tau
from pathlib import Path


class Obj:
    def __init__(self, stream):
        self.stream = stream
        self.vertex_count = 0

    def object(self, name):
        self.stream.write(f"o {name}\n")

    def mesh(self, vertices, faces):
        for x, y, z in vertices:
            self.stream.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
        for face in faces:
            indices = " ".join(str(self.vertex_count + i + 1) for i in face)
            self.stream.write(f"f {indices}\n")
        self.vertex_count += len(vertices)

    def box(self, center, half):
        x, y, z = center
        dx, dy, dz = half
        corners = [
            (x - dx, y - dy, z - dz), (x + dx, y - dy, z - dz),
            (x + dx, y + dy, z - dz), (x - dx, y + dy, z - dz),
            (x - dx, y - dy, z + dz), (x + dx, y - dy, z + dz),
            (x + dx, y + dy, z + dz), (x - dx, y + dy, z + dz),
        ]
        self.mesh(corners, [
            (3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ])

    def wheel(self, x, z):
        segments = 24
        # The cylinder axis is X. The centre is 0.43 m above the ground.
        vertices = [
            (x + side, 0.43 + 0.43 * cos(tau * i / segments),
             z + 0.43 * sin(tau * i / segments))
            for side in (-0.20, 0.20)
            for i in range(segments)
        ]
        faces = [
            tuple(reversed(range(segments))),
            tuple(range(segments, 2 * segments)),
        ]
        for i in range(segments):
            following = (i + 1) % segments
            faces.append((i, following, following + segments, i + segments))
        self.mesh(vertices, faces)


def build(stream):
    obj = Obj(stream)
    obj.object("chassis")
    for x in (-0.47, 0.47):
        obj.box((x, 0.72, 0.30), (0.08, 0.10, 2.05))
    for z in (-1.45, 0.0, 1.97):
        obj.box((0.0, 0.72, z), (0.55, 0.08, 0.08))
    obj.box((0.0, 0.62, 3.20), (0.10, 0.06, 0.85))
    obj.box((0.0, 0.55, 4.05), (0.12, 0.04, 0.12))

    obj.object("bed")
    obj.box((0.0, 0.90, 0.45), (1.05, 0.02, 2.10))
    for x in (-1.03, 1.03):
        obj.box((x, 1.22, 0.45), (0.02, 0.30, 2.10))
    obj.box((0.0, 1.22, 2.53), (1.01, 0.30, 0.02))

    obj.object("tailgate")
    obj.box((0.0, 1.22, -1.69), (1.05, 0.30, 0.02))

    for axle, z in (("front", 0.50), ("rear", -0.50)):
        for side, x in (("left", 0.875), ("right", -0.875)):
            obj.object(f"wheel_{axle}_{side}")
            obj.wheel(x, z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="path for a new OBJ file")
    args = parser.parse_args()
    try:
        with args.output.open("x", encoding="ascii", newline="\n") as stream:
            build(stream)
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
