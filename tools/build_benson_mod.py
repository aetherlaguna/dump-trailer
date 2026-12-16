"""Install the fifth-wheel Benson-style articulated test vehicle."""

import argparse
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

from benson_reference_mesh import AXLES, BED_ORIGIN, HOIST_BASE, HOIST_END, HOIST_STAGE_COUNT, build_reference_model


MOD_ID = "aetherlaguna_benson"
ITEM_ID = "benson_articulado"
NAME = "Benson - Articulado"

MANIFEST = f"""format = 2
id = "{MOD_ID}"
name = "{NAME}"
author = "AetherLaguna"
version = 8

[[item]]
id = "{ITEM_ID}"
file = "benson.toml"
"""

MACHINE = f"""name = "{NAME}"

[scripts]
render = "benson_render.luau"

[model]
file = "benson.mesh"
rig = "benson_rig.toml"
frames = [{{ body = "tractor" }}, {{ body = "trailer_frame" }}, {{ body = "bed" }}, {{ tailgate = "tailgate" }}]

[model.paint]
bed = [0.72, 0.74, 0.76]

[[body]]
name = "tractor"
mass = 8200
center_of_mass = [0.0, 0.92, -0.24]
hull = true
shape = [
  {{ box = [0.57, 0.19, 3.65], at = [0.0, 0.83, -0.22] }},
  {{ box = [0.95, 0.98, 0.96], at = [0.0, 1.94, 2.94] }},
]

[[body]]
name = "fifth_plate"
origin = [0.0, 1.10, -2.05]
mass = 85
center_of_mass = [0.0, 1.10, -2.05]
shape = [{{ box = [0.10, 0.04, 0.10], at = [0.0, 1.10, -2.05] }}]

[[body]]
name = "trailer_frame"
origin = [0.0, 0.0, -6.59]
mass = 2600
center_of_mass = [0.0, 0.80, -7.10]
damping = {{ linear = 0.04, angular = 0.48 }}
solver = {{ velocity_steps = 18, position_steps = 8 }}
hull = true
shape = [
  {{ box = [0.58, 0.15, 5.15], at = [0.0, 0.91, -7.45] }},
  {{ box = [0.59, 0.06, 0.36], at = [0.0, 1.13, -2.05] }},
]

[[body]]
name = "bed"
origin = [0.0, 1.17, -12.86]
mass = 1750
inertia = "shapes"
damping = {{ linear = 0.04, angular = 0.45 }}
hull = true
bears = true
grains = true
shape = [
  {{ hopper = {{ floor_half_width = 0.88, rail_half_width = 1.03, floor_y = 1.28, knee_y = 1.60, rail_y = 3.06, front_z = -1.48, chute_z = -12.72, lip_z = -13.08, lip_rise = 0.04, front_lean_deg = 0.0, thickness = 0.065 }} }},
  {{ box = [0.07, 0.80, 5.50], at = [1.14, 2.32, -7.05] }},
  {{ box = [0.07, 0.80, 5.50], at = [-1.14, 2.32, -7.05] }},
  {{ box = [1.03, 0.78, 0.07], at = [0.0, 2.30, -1.43] }},
]

[[joint]]
name = "fifth_wheel"
kind = "articulation"
parent = "tractor"
child = "fifth_plate"
at = [0.0, 1.10, -2.05]
axes = [
  {{ name = "roll", axis = [0.0, 0.0, 1.0], min_deg = -6, max_deg = 6 }},
  {{ name = "yaw", axis = [0.0, 1.0, 0.0], min_deg = -72, max_deg = 72 }},
]

[[joint]]
name = "fifth_pitch"
kind = "hinge"
parent = "fifth_plate"
child = "trailer_frame"
at = [0.0, 1.10, -2.05]
axis = [1.0, 0.0, 0.0]
min_deg = -9
max_deg = 24

[[joint]]
name = "tip"
kind = "hinge"
parent = "trailer_frame"
child = "bed"
at = [0.0, 1.17, -12.86]
axis = [-1.0, 0.0, 0.0]
min_deg = 0
max_deg = 48

[[roll_spring]]
name = "fifth_roll_stability"
joint = "fifth_wheel.roll"
body = "tractor"
axle = "tractor_rear"
k = 8.0
from_deg = 0.5
to_deg = 3.0
max = 0.28

[[seat]]
name = "cab"
body = "tractor"
part = "cab_seat"
eye = [0.61, 2.36, 2.93]
spring = {{ hz = 1.8, damping = 0.65, travel = 0.025 }}
fov_deg = 90
chase_focus = {{ body = "tractor", at = [0.0, 1.6, 1.1] }}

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
name = "parking"
label = "Parking brake"
kind = "hold"
key = "B"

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

[[road_drive]]
name = "drive"
engine = "engine"
axles = ["tractor_front", "tractor_rear"]
throttle = "throttle.value"
brake = "brake.value"
park = "parking.value"
steer = "steering.value"
steer_max_deg = 32
steer_rate = 1.1
brake_torque = 9800
max_speed = 12.0
engine_torque = 1250
torque_curve = [0.65, 1.0, 0.78]
torque_peak_at = 0.46
engine_inertia = 2.5
gear_ratios = [7.0, 4.7, 3.3, 2.1, 1.2]
reverse_ratios = [-5.8]
differential_ratio = 5.8
shift_down_idle = 1.45
shift_up_frac = 0.88

[[pump]]
name = "pump"
engine = "engine"

[[ram]]
name = "hoist"
joint = "tip"
pump = "pump"
ask = "tip.value"
rate_deg = 2.8
relief = 850000
inertia = 8200
load = {{ container = "bed", reach = 5.4 }}

[[container]]
name = "bed"
body = "bed"
tip = "tip"
crown = 0.42
load_rise = 0.12
metal = true
sells = true

[[tailgate]]
name = "tailgate"
container = "bed"
part = "tailgate"
pivot = [0.0, 3.73, -13.20]
foot = [0.0, 1.42, -13.20]
bend = [0.0, 1.69, -13.20]
top = [0.0, 3.64, -13.20]
half_width = 1.28
thickness = 0.045
open_deg = 2
chain_eye = [1.29, 3.85, -12.58]
chain_slack = 0.10
chain_anchor = {{ body = "trailer_frame", at = [1.29, 1.08, -12.12] }}

[wheels]
radius = 0.54
width = 0.40
rim_radius = 0.26
mass = 140
suspension_min = 0.05
suspension_max = 0.1295
suspension_freq = 2.5
suspension_damping = 0.6
tyre_freq = 3.0
tyre_damping = 0.9
tyre_pressure = 490
friction = 1.0
longitudinal_friction = 0.95
lateral_friction = 0.94
slide_shear = 0.72
wear = 3
shear_gain = 3
rolling_resistance = 0.03
compact_depth = 0.6

[[axle]]
name = "tractor_front"
body = "tractor"
z = 2.54
y = 0.54
track = 2.06
mount = "tyre"

[[axle]]
name = "tractor_rear"
body = "tractor"
z = -3.23
y = 0.54
track = 2.06
mount = "tyre"

[[axle]]
name = "trailer_front"
body = "trailer_frame"
z = -10.302
y = 0.54
track = 2.06
mount = "tyre"

[[axle]]
name = "trailer_rear"
body = "trailer_frame"
z = -11.667
y = 0.54
track = 2.06
mount = "tyre"

[[bogie]]
name = "tractor_running_gear"
axles = ["tractor_front", "tractor_rear"]
pitch_max_deg = 1
rate = 0.6

[[bogie]]
name = "trailer_tandem"
axles = ["trailer_front", "trailer_rear"]
pitch_max_deg = 8
rate = 0.6
"""


def build_rig():
    blocks = [
        f'[[posed]]\npart = "{part}"\nframe = {frame}'
        for part, frame in (("tractor", 0), ("trailer_frame", 1),
                            ("hooklift_rear_module", 1), ("bed", 2), ("tailgate", 3))
    ]

    for index, (axle, frame) in enumerate(AXLES):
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


def build_render():
    _, base_y, base_z = HOIST_BASE
    _, tip_y, tip_z = BED_ORIGIN
    _, end_y, end_z = HOIST_END
    return f"""-- Original mounting positions in the frame's rest coordinates.
local BASE_Y, BASE_Z = {base_y}, {base_z}
local TIP_Y, TIP_Z = {tip_y}, {tip_z}
local END_Y, END_Z = {end_y - tip_y:.6f}, {end_z - tip_z:.6f}
local HOIST_STAGES = {HOIST_STAGE_COUNT}
local barrel = machine.part("hoist_barrel")
local shaft = machine.part("hoist_shaft")
local tractor = machine.body("tractor")
local tagRight = machine.part("wheel_tractor_tag_r")
local tagLeft = machine.part("wheel_tractor_tag_l")
local tagAngle = 0
local rockers, stages = {{}}, {{}}
for i = 1, HOIST_STAGES do
    rockers[i] = machine.part("hoist_rocker_" .. i)
    stages[i] = machine.part("hoist_stage_" .. i)
end

local function cylinderAngle(tip)
    local angle = math.rad(tip)
    local y = TIP_Y + END_Y * math.cos(angle) + END_Z * math.sin(angle)
    local z = TIP_Z - END_Y * math.sin(angle) + END_Z * math.cos(angle)
    return math.deg(math.atan2(y - BASE_Y, z - BASE_Z))
end

local rest = cylinderAngle(0)
function render(dt)
    local tip = machine.joint("tip")
    local lean = cylinderAngle(tip) - rest
    barrel:turn(lean)
    shaft:turn(lean - tip)
    for i = 1, HOIST_STAGES do
        rockers[i]:turn(tip)
        stages[i]:turn(lean - tip)
    end

    -- The format has two physical running lines; this fifth axle is visual.
    local velocity = vector.dot(tractor:velocity(), tractor:forward())
    tagAngle = (tagAngle + math.deg(velocity * dt / 0.54)) % 360
    tagRight:turn(tagAngle)
    tagLeft:turn(tagAngle)
end
"""


def install(mods_dir, game, archive_reader, archive, reader_dir, dump_archive):
    target = mods_dir / MOD_ID
    if target.exists():
        raise FileExistsError(f"Package already installed: {target}")
    staging = mods_dir / f".{MOD_ID}-{uuid4().hex}"
    staging.mkdir()
    try:
        for name, data in (
            ("mod.toml", MANIFEST), ("benson.toml", MACHINE),
            ("benson_rig.toml", build_rig()), ("benson_render.luau", build_render())
        ):
            (staging / name).write_text(data, encoding="utf-8")
        with (staging / "benson.mesh").open("wb") as stream:
            build_reference_model(stream, game, archive_reader, archive, reader_dir, dump_archive)
        staging.rename(target)
    finally:
        if staging.exists():
            rmtree(staging)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mods_dir", type=Path, help="existing native mods directory")
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--archive-reader", type=Path, required=True)
    parser.add_argument("--benson-zip", type=Path, required=True)
    parser.add_argument("--i3d-reader", type=Path, required=True)
    parser.add_argument("--dump-truck-zip", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(install(args.mods_dir.resolve(strict=True), args.game, args.archive_reader,
                      args.benson_zip, args.i3d_reader, args.dump_truck_zip))
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
