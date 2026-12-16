"""Install the native format 2 trailer model and physics preview."""

import argparse
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

from generate_model import NativeMesh, build_geometry


MOD_ID = "aetherlaguna_trailer"
MANIFEST = """format = 2
id = "aetherlaguna_trailer"
name = "dump trailer"
author = "AetherLaguna"
version = 2

[[item]]
id = "aetherlaguna_tipper"
file = "trailer.toml"
"""

TRAILER = """name = "dump trailer"

[model]
file = "trailer.mesh"
rig = "trailer_rig.toml"
frames = [{ body = "chassis", at = [0.0, 0.0, 0.0] }, { tailgate = "tailgate" }]

[model.paint]
bed = [0.76, 0.45, 0.17]

[[seat]]
name = "operator"
body = "chassis"
part = "operator_seat"
eye = [0.0, 1.74, 3.12]
spring = { hz = 1.8, damping = 0.65, travel = 0.025 }
fov_deg = 85
chase_focus = { body = "chassis", at = [0.0, 1.2, 0.7] }
chase_set = "drive"

[[body]]
name = "chassis"
part = "chassis"
mass = 1300
center_of_mass = [0.0, 0.70, 0.40]
hull = true
shape = [
  { box = [0.55, 0.10, 2.05], at = [0.0, 0.72, 0.30] },
  { box = [0.10, 0.06, 0.85], at = [0.0, 0.62, 3.20] },
]

[[body]]
name = "bed"
part = "bed"
origin = [0.0, 0.86, -1.70]
mass = 760
bears = true
grains = true
shape = [
  { hopper = { floor_half_width = 1.01, rail_half_width = 1.03, floor_y = 0.92, knee_y = 0.96, rail_y = 1.52, front_z = 2.51, chute_z = -1.25, lip_z = -1.65, lip_rise = 0.0, front_lean_deg = 0.0, thickness = 0.04 } },
]

[[joint]]
name = "tip"
kind = "hinge"
parent = "chassis"
child = "bed"
at = [0.0, 0.86, -1.70]
axis = [-1.0, 0.0, 0.0]
min_deg = 0
max_deg = 50

[[control]]
name = "raise_bed"
label = "Dump bed"
kind = "axis"
key = "O / I"
ends = ["lower", "raise"]

[[engine]]
name = "hydraulic_engine"
seat = "operator"
start_s = 0.7
idle_rpm = 750
rated_rpm = 1800

# Native station vehicles require a drive unit. The throttle is fixed at zero.
[[road_drive]]
name = "station_drive"
engine = "hydraulic_engine"
axles = ["front", "rear"]
throttle = 0.0
steer = 0.0
brake = 0.0
park = 0.0
steer_max_deg = 1
steer_rate = 0.8
brake_torque = 3000
max_speed = 1
engine_torque = 1
torque_curve = [0.65, 1.0, 0.75]
torque_peak_at = 0.45
engine_inertia = 0.6
gear_ratios = [3.4]
reverse_ratios = [-3.4]
differential_ratio = 4.0
shift_down_idle = 1.4
shift_up_frac = 0.86

[[pump]]
name = "hoist_pump"
engine = "hydraulic_engine"

[[ram]]
name = "hoist"
joint = "tip"
pump = "hoist_pump"
ask = "raise_bed.value"
rate_deg = 3.5
relief = 250000
load = { container = "bed", reach = 2.1 }

[[container]]
name = "bed"
body = "bed"
crown = 0.85
load_rise = 0.4
tip = "tip"
metal = true
sells = true

[[tailgate]]
name = "tailgate"
container = "bed"
pivot = [0.0, 1.54, -1.69]
foot = [0.0, 0.92, -1.69]
bend = [0.0, 1.02, -1.69]
top = [0.0, 1.52, -1.69]
half_width = 1.05
thickness = 0.04
open_deg = 2
chain_eye = [1.07, 1.66, -1.36]
chain_slack = 0.10
chain_anchor = { body = "chassis", at = [1.07, 0.72, -0.76] }
part = "tailgate"

[wheels]
radius = 0.43
width = 0.40
rim_radius = 0.20
mass = 60
tyre_freq = 2.0
tyre_damping = 0.5
tyre_pressure = 120
friction = 1.0
wear = 3
shear_gain = 5
rolling_resistance = 0.03
compact_depth = 0.6

[[axle]]
name = "front"
body = "chassis"
z = 0.50
y = 0.43
track = 1.75
mount = "tyre"

[[axle]]
name = "rear"
body = "chassis"
z = -0.50
y = 0.43
track = 1.75
mount = "tyre"

[[recovery]]
body = "chassis"
side = "front"
at = [0.0, 0.55, 4.05]
"""

AXLE_RIG = """[[rigid_axle]]
part = "axle_front"
wheels = [0, 1]
frame = 0

[[rigid_axle]]
part = "axle_rear"
wheels = [2, 3]
frame = 0

"""

WHEELS = (
    "wheel_front_right", "wheel_front_left", "wheel_rear_right", "wheel_rear_left"
)


def install(mods_dir):
    destination = mods_dir / MOD_ID
    if destination.exists():
        raise FileExistsError(f"Package already installed: {destination}")

    staging = mods_dir / f".{MOD_ID}-{uuid4().hex}"
    staging.mkdir()
    try:
        rig = "".join(
            f'[[road_wheel]]\npart = "{part}"\nwheel = {index}\n\n'
            for index, part in enumerate(WHEELS)
        )
        for name, content in (
            ("mod.toml", MANIFEST), ("trailer.toml", TRAILER), ("trailer_rig.toml", rig + AXLE_RIG)
        ):
            (staging / name).write_text(content, encoding="utf-8")
        with (staging / "trailer.mesh").open("wb") as stream:
            mesh = NativeMesh(stream)
            build_geometry(mesh)
            mesh.object("operator_seat", (0.0, 0.82, 3.12))
            mesh.finish()
        staging.rename(destination)
    finally:
        if staging.exists():
            rmtree(staging)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mods_dir", type=Path, help="existing native mods directory in the game profile")
    args = parser.parse_args()
    try:
        print(install(args.mods_dir.resolve(strict=True)))
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
