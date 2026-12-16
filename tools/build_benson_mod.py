"""Install the fifth-wheel Benson-style articulated test vehicle."""

import argparse
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

from generate_model import NativeMesh, box, wheel


MOD_ID = "aetherlaguna_benson"
ITEM_ID = "benson_articulado"
NAME = "Benson - Articulado"

MANIFEST = f"""format = 2
id = "{MOD_ID}"
name = "{NAME}"
author = "AetherLaguna"
version = 1

[[item]]
id = "{ITEM_ID}"
file = "benson.toml"
"""

MACHINE = f"""name = "{NAME}"

[model]
file = "benson.mesh"
rig = "benson_rig.toml"
frames = [{{ body = "tractor" }}, {{ body = "trailer_frame" }}, {{ body = "bed" }}, {{ tailgate = "tailgate" }}]

[model.paint]
bed = [0.72, 0.74, 0.76]

[[body]]
name = "tractor"
part = "tractor"
mass = 6000
center_of_mass = [0.0, 0.82, 0.30]
hull = true
shape = [
  {{ box = [0.55, 0.17, 1.70], at = [0.0, 0.70, 0.15] }},
  {{ box = [0.88, 0.72, 0.53], at = [0.0, 1.51, 0.18] }},
  {{ box = [0.49, 0.28, 0.68], at = [0.0, 1.15, 1.37] }},
]

[[body]]
name = "trailer_frame"
part = "trailer_frame"
origin = [0.0, 0.0, -4.9]
mass = 2600
center_of_mass = [0.0, 0.80, -4.80]
hull = true
shape = [
  {{ box = [0.56, 0.15, 3.12], at = [0.0, 0.79, -4.83] }},
  {{ box = [0.56, 0.06, 0.34], at = [0.0, 1.14, -1.45] }},
]

[[body]]
name = "bed"
part = "bed"
origin = [0.0, 0.98, -7.95]
mass = 1750
bears = true
grains = true
shape = [
  {{ hopper = {{ floor_half_width = 0.97, rail_half_width = 1.09, floor_y = 1.05, knee_y = 1.14, rail_y = 2.14, front_z = -1.85, chute_z = -7.52, lip_z = -7.92, lip_rise = 0.04, front_lean_deg = 0.0, thickness = 0.045 }} }},
]

[[joint]]
name = "fifth_wheel"
kind = "articulation"
parent = "tractor"
child = "trailer_frame"
at = [0.0, 1.18, -1.45]
axes = [
  {{ name = "roll", axis = [0.0, 0.0, 1.0], min_deg = -12, max_deg = 12 }},
  {{ name = "yaw", axis = [0.0, 1.0, 0.0], min_deg = -42, max_deg = 42, hz = 3.0, damping = 0.9 }},
]

[[joint]]
name = "tip"
kind = "hinge"
parent = "trailer_frame"
child = "bed"
at = [0.0, 0.98, -7.95]
axis = [-1.0, 0.0, 0.0]
min_deg = 0
max_deg = 48

[[steer]]
name = "articulated_steering"
joint = "fifth_wheel.yaw"
engine = "engine"
ask = "steering.value"
held = true
torque = 65000
rate_deg = 26

[[seat]]
name = "cab"
body = "tractor"
part = "cab_seat"
eye = [0.40, 1.97, 0.14]
spring = {{ hz = 1.8, damping = 0.65, travel = 0.025 }}
fov_deg = 90
chase_focus = {{ body = "tractor", at = [0.0, 1.4, 0.1] }}

[[control]]
name = "throttle"
label = "Drive"
kind = "axis"
ends = ["reverse", "forward"]
key = "W / S"

[[control]]
name = "steering"
label = "Steer"
kind = "axis"
ends = ["right", "left"]
key = "A / D"

[[control]]
name = "brake"
label = "Brake"
kind = "hold"
key = "Space"

[[control]]
name = "tip"
label = "Trailer bed"
kind = "axis"
ends = ["lower", "raise"]
key = "O / I"

[[engine]]
name = "engine"
seat = "cab"
start_s = 0.8
idle_rpm = 700
rated_rpm = 2100
power = 175000

[[wheel_drive]]
name = "drive"
engine = "engine"
axles = ["tractor_axle"]
throttle = "throttle.value"
brake = "brake.value"
rimpull = 28000
rise_s = 0.5
brake_rise_s = 0.11
top_speed = 10.0
gear_ratios = [5.0, 3.0, 1.8, 1.1]
reverse_ratios = [-4.0]
differential_ratio = 16

[[pump]]
name = "pump"
engine = "engine"

[[ram]]
name = "hoist"
joint = "tip"
pump = "pump"
ask = "tip.value"
rate_deg = 4.0
relief = 330000
load = {{ container = "bed", reach = 3.1 }}

[[container]]
name = "bed"
body = "bed"
tip = "tip"
crown = 0.75
load_rise = 0.22
metal = true
sells = true

[[tailgate]]
name = "tailgate"
container = "bed"
part = "tailgate"
pivot = [0.0, 2.15, -7.97]
foot = [0.0, 1.05, -7.97]
bend = [0.0, 1.20, -7.97]
top = [0.0, 2.14, -7.97]
half_width = 1.10
thickness = 0.045
open_deg = 2
chain_eye = [1.12, 2.24, -7.50]
chain_slack = 0.10
chain_anchor = {{ body = "trailer_frame", at = [1.12, 0.79, -7.05] }}

[wheels]
radius = 0.43
width = 0.40
rim_radius = 0.20
mass = 95
tyre_freq = 2.4
tyre_damping = 0.7
tyre_pressure = 220
friction = 1.0
wear = 3
shear_gain = 3
rolling_resistance = 0.03
compact_depth = 0.6

[[axle]]
name = "tractor_axle"
body = "tractor"
z = 1.02
y = 0.43
track = 1.92
mount = "tyre"

[[axle]]
name = "trailer_front"
body = "trailer_frame"
z = -5.92
y = 0.43
track = 1.92
mount = "tyre"

[[axle]]
name = "trailer_rear"
body = "trailer_frame"
z = -7.24
y = 0.43
track = 1.92
mount = "tyre"

[[bogie]]
name = "trailer_tandem"
axles = ["trailer_front", "trailer_rear"]
pitch_max_deg = 14
rate = 0.6
"""

AXLES = (("tractor", 1.02, 0), ("mid", -5.92, 1), ("rear", -7.24, 1))


def build_model(stream):
    mesh = NativeMesh(stream)
    blue = (10, (41, 73, 102))
    charcoal = (10, (39, 41, 44))
    steel = (10, (137, 143, 145))
    glass = (10, (41, 64, 77))
    mesh.object("tractor", (0.0, 0.0, 0.0))
    for x in (-0.46, 0.46):
        box(mesh, (x, 0.70, 0.13), (0.085, 0.14, 1.69), material=charcoal)
    box(mesh, (0.0, 1.44, 0.19), (0.89, 0.33, 0.51), material=blue)
    box(mesh, (0.0, 1.93, 0.18), (0.83, 0.22, 0.47), material=glass)
    box(mesh, (0.0, 2.17, 0.17), (0.91, 0.065, 0.54), material=blue)
    box(mesh, (0.0, 1.19, 1.42), (0.53, 0.28, 0.66), material=blue)
    box(mesh, (0.0, 1.20, 2.08), (0.49, 0.23, 0.025), material=steel)
    box(mesh, (0.0, 0.70, 2.11), (1.06, 0.11, 0.09), material=steel)
    box(mesh, (0.0, 1.08, -1.45), (0.58, 0.10, 0.35), material=steel)
    mesh.object("cab_seat", (0.40, 1.28, 0.12))

    mesh.object("trailer_frame", (0.0, 0.0, -4.9))
    for x in (-0.46, 0.46):
        box(mesh, (x, 0.78, -4.83), (0.085, 0.15, 3.12), material=charcoal)
    box(mesh, (0.0, 1.10, -1.45), (0.53, 0.08, 0.32), material=steel)
    box(mesh, (0.0, 0.64, -7.90), (1.11, 0.10, 0.085), material=charcoal)

    mesh.object("bed", (0.0, 0.98, -7.95))
    box(mesh, (0.0, 1.02, -4.88), (0.99, 0.035, 3.04), material=steel)
    for side in (-1, 1):
        box(mesh, (side * 1.025, 1.60, -4.88), (0.032, 0.54, 3.04), lean=side * 0.095)
        box(mesh, (side * 1.08, 2.15, -4.88), (0.05, 0.035, 3.04), material=steel)
        for z in (-2.62, -3.79, -4.96, -6.13, -7.29):
            box(mesh, (side * 1.052, 1.60, z), (0.026, 0.50, 0.035), lean=side * 0.095)
    box(mesh, (0.0, 1.60, -1.85), (1.02, 0.54, 0.035))
    mesh.object("tailgate", (0.0, 2.15, -7.97))
    box(mesh, (0.0, 1.60, -7.97), (1.10, 0.54, 0.03))
    for x in (-0.88, 0.88):
        box(mesh, (x, 1.12, -8.011), (0.08, 0.031, 0.01), material=(10, (175, 29, 26)))

    for axle, z, _ in AXLES:
        mesh.object(f"axle_{axle}", (0.0, 0.43, z))
        box(mesh, (0.0, 0.43, z), (0.96, 0.055, 0.065), material=charcoal)
        for side, x in (("r", -0.96), ("l", 0.96)):
            mesh.object(f"wheel_{axle}_{side}", (x, 0.43, z))
            wheel(mesh, x, z)
    mesh.finish()


def build_rig():
    blocks = []
    for index, (axle, _, frame) in enumerate(AXLES):
        first = index * 2
        for wheel_index, side in enumerate(("r", "l"), start=first):
            blocks.append(
                f'[[road_wheel]]\npart = "wheel_{axle}_{side}"\nwheel = {wheel_index}'
            )
        blocks.append(
            f'[[rigid_axle]]\npart = "axle_{axle}"\n'
            f'wheels = [{first}, {first + 1}]\nframe = {frame}'
        )
    return "\n\n".join(blocks) + "\n"


def install(mods_dir):
    target = mods_dir / MOD_ID
    if target.exists():
        raise FileExistsError(f"Package already installed: {target}")
    staging = mods_dir / f".{MOD_ID}-{uuid4().hex}"
    staging.mkdir()
    try:
        for name, data in (
            ("mod.toml", MANIFEST), ("benson.toml", MACHINE), ("benson_rig.toml", build_rig())
        ):
            (staging / name).write_text(data, encoding="utf-8")
        with (staging / "benson.mesh").open("wb") as stream:
            build_model(stream)
        staging.rename(target)
    finally:
        if staging.exists():
            rmtree(staging)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mods_dir", type=Path, help="existing native mods directory")
    args = parser.parse_args()
    try:
        print(install(args.mods_dir.resolve(strict=True)))
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
