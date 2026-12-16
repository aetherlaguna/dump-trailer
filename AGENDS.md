# AGENTS.md

## 1. Project Overview

Develop a fully functional dump trailer mod exclusively for the Dirt Town game.

The trailer must support vehicle attachment, material loading, transportation, hydraulic tipping and material dumping using the game's native systems whenever possible.

- Project name: Dirt Town Dump Trailer
- Author: AetherLaguna
- Initial version: 0.1.0
- Target platform: Windows
- Target game: Dirt Town
- Distribution: Local installation and future Steam Workshop publication

## 2. Development Objectives

Develop a trailer capable of:

- Attaching and detaching from compatible vehicles.
- Operating without an independent engine.
- Using the towing vehicle's movement.
- Supporting physical wheels and suspension.
- Receiving materials from excavators and loaders.
- Transporting materials using the native terrain system.
- Raising and lowering the dump bed.
- Opening and closing the rear tailgate.
- Discharging materials onto the terrain.
- Maintaining physical stability during transportation and dumping.
- Preserving material quantities during loading and unloading.
- Supporting multiplayer when permitted by the game.

Prioritize functionality over visual complexity during initial development.

## 3. Initial Trailer Specifications

Use the following values as provisional development parameters:

| Property | Initial value |
|---|---|
| Trailer type | Hydraulic dump trailer |
| Axles | 2 |
| Wheels | 4 |
| Empty mass | 1,200 kg |
| Payload | 5,000 kg |
| Volume | 4 m³ |
| Length | 4.5 m |
| Width | 1.9 m |
| Height | 1.8 m |
| Maximum tipping angle | 55 degrees |
| Hydraulic cylinders | 1 |
| Tailgate | Top-hinged |
| Coupling | Drawbar hitch |
| Brakes | Subject to native support |
| Materials | All compatible native loose materials |

These values are configurable and must be adjusted according to physics tests and towing vehicle compatibility.

## 4. Documentation and References

Always inspect current documentation and existing functional examples before implementing game-specific configurations.

Primary references:

- DirtTownModLoader:
  https://github.com/veilednet/DirtTownModLoader

- Official modding documentation:
  https://github.com/veilednet/DirtTownModLoader/blob/main/docs/OFFICIAL_MODS.md

- Mod development guide:
  https://github.com/veilednet/DirtTownModLoader/blob/main/docs/MAKING_MODS.md

- Dirt Town installation files.
- Native dump trucks and trailers.
- Native hydraulic systems.
- Native material transportation systems.
- Existing Toyota Bandeirante project.
- Functional community-created trailer mods.

Never invent undocumented TOML properties, scripting functions, native APIs or binary formats.

When documentation is incomplete, inspect functional examples and document findings.

## 5. Technical Priorities

Use the following implementation priority:

1. Native Dirt Town modding capabilities.
2. Existing official vehicle and trailer configurations.
3. Documented native scripting interfaces.
4. Community Mod Loader capabilities.
5. Custom extensions only when strictly necessary.

Do not modify the original game executable or overwrite original game assets.

## 6. Development Environment

The development environment already includes:

- Git.
- Python.
- Blender.
- Codex CLI.
- Dirt Town.
- Dirt Town Mod Loader.

Automatically detect executable paths and existing game installations when possible.

Do not reinstall available dependencies unnecessarily.

## 7. Project Structure

```text
dirttown-dump-trailer/
├── AGENTS.md
├── README.md
├── CHANGELOG.md
├── LICENSE
├── .gitignore
├── pyproject.toml
├── assets/
│   ├── blender/
│   ├── models/
│   ├── textures/
│   ├── sounds/
│   └── references/
├── src/
│   ├── config/
│   ├── physics/
│   ├── rigging/
│   └── scripts/
├── references/
│   ├── official/
│   └── community/
├── tools/
│   ├── analyze_mod.py
│   ├── generate_model.py
│   ├── export_model.py
│   ├── convert_model.py
│   ├── build.py
│   ├── validate.py
│   ├── install.py
│   ├── uninstall.py
│   └── analyze_logs.py
├── tests/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── MOD_FORMAT.md
│   ├── PHYSICS.md
│   ├── MATERIAL_SYSTEM.md
│   ├── HYDRAULICS.md
│   └── ROADMAP.md
├── dist/
└── logs/
```

This structure represents the development repository, not necessarily the final package structure required by Dirt Town.

## 8. 3D Modeling Requirements

Use Blender and Python procedural modeling for the initial prototype.

Generate original geometry specifically for Dirt Town.

Use separate components for:

- Chassis.
- Drawbar.
- Hitch.
- Dump bed.
- Rear tailgate.
- Hydraulic cylinder.
- Hydraulic piston.
- Front axle.
- Rear axle.
- Four wheels.
- Mudguards.
- Suspension.
- Rear lights.
- Collision geometry.
- Material container geometry.

Use meaningful object names.

Preserve independent transforms and origins for movable components.

Place articulation pivots accurately.

Use consistent metric dimensions.

Inspect the game's coordinate system before exporting models.

Do not merge components that require independent physics or animation.

### Proposed model hierarchy

```text
dump_trailer
├── chassis
│   ├── drawbar
│   ├── hitch
│   └── mudguards
├── dump_bed
│   └── tailgate
├── hydraulic_cylinder
├── hydraulic_piston
├── wheel_fl
├── wheel_fr
├── wheel_rl
├── wheel_rr
└── reference_points
```

Validate actual object names and hierarchy requirements against functional game examples.

## 9. Physics Requirements

Investigate and implement:

- Trailer chassis mass.
- Center of mass.
- Moment of inertia.
- Collision geometry.
- Wheel radius.
- Wheel width.
- Suspension travel.
- Suspension damping.
- Rolling resistance.
- Tire friction.
- Hitch articulation.
- Dump bed articulation.
- Tailgate articulation.
- Payload weight distribution.
- Dynamic center of gravity.
- Trailer stability.

The trailer must not contain an independent propulsion system unless required by the documented native implementation.

Avoid unrealistic physics values intended to hide implementation problems.

## 10. Hydraulic System

Implement the dump mechanism using the native hydraulic or articulation system.

Required behavior:

- Raise the dump bed.
- Lower the dump bed.
- Respect mechanical movement limits.
- Maintain stable articulation.
- Synchronize hydraulic visual components.
- Prevent invalid joint positions.
- Support controlled dumping.

Proposed operational states:

- LOWERED
- RAISING
- RAISED
- LOWERING

These states represent conceptual behavior and must not be treated as confirmed native game API constants.

Prefer native controls exposed through the towing vehicle.

Investigate how attached implements receive control inputs.

## 11. Material System

Material handling is a core requirement.

Investigate how native dump trucks and trailers implement:

- Material loading.
- Material storage.
- Container volume.
- Maximum fill level.
- Material weight.
- Material visualization.
- Material discharge.
- Terrain deformation.
- Multiple material types.
- Multiplayer synchronization.

The trailer must receive compatible materials from native machines.

Dumping must use native material behavior whenever possible.

Do not simulate material dumping using purely visual particles that fail to interact with the terrain.

Material must not disappear, duplicate or become detached from its physical container.

Determine whether the tailgate and dump angle influence discharge through native physics or configuration.

Document any limitations.

## 12. Vehicle Compatibility

The trailer should support:

- Toyota Bandeirante Pickup.
- Toyota Bandeirante Short.
- Toyota Bandeirante Service.
- Native compatible pickup trucks.
- Other compatible community vehicles.

Avoid hardcoded dependencies on a specific vehicle.

Use native hitch categories and attachment definitions discovered in existing configurations.

The trailer must remain an independently installable mod.

## 13. Asset Pipeline

Implement and validate the following workflow:

```text
Python procedural generation
          |
          v
Blender source model
          |
          v
GLB export
          |
          v
Dirt Town compatible conversion
          |
          v
Native MESH assets
          |
          v
TOML configuration
          |
          v
Mod validation
          |
          v
Mod packaging
          |
          v
Local installation
          |
          v
In-game testing
```

Identify the exact conversion tools and supported arguments before implementing automated conversion.

Do not assume that MESH-to-GLB tools also support GLB-to-MESH conversion.

## 14. Git Workflow

Git is mandatory.

Follow Conventional Commits.

Allowed commit types:

- feat
- fix
- docs
- refactor
- test
- chore
- build
- perf
- style
- ci

### Atomic file commits

Every individually modified, created or deleted file must have its own commit.

Never group multiple modified files into a single commit.

Before committing:

1. Inspect the file changes.
2. Validate the affected file.
3. Stage only that file.
4. Create a semantic commit.
5. Push the commit to the configured remote.
6. Verify the push result.

Example:

```bash
git add -- README.md
git commit -m "docs: add project overview"
git push
```

```bash
git add -- tools/generate_model.py
git commit -m "feat: implement procedural trailer model"
git push
```

Never use `git add .` or `git commit -am`.

Always push after each commit.

If the remote is unavailable:

- Preserve the local commit.
- Report the connectivity or authentication error.
- Retry synchronization when connectivity becomes available.
- Never falsely report a successful push.

Before starting development:

- Inspect repository status.
- Inspect the current branch.
- Inspect configured remotes.
- Verify remote connectivity.
- Preserve existing history and user changes.

Never force-push, rewrite history or delete remote branches without explicit authorization.

## 15. Repository Security

Never commit:

- GitHub credentials.
- Authentication tokens.
- Personal configuration files.
- Complete game installations.
- Proprietary game assets.
- Unauthorized third-party models.
- Local save files.
- Temporary Blender files.
- Virtual environments.
- Generated logs.
- Machine-specific paths.

Verify asset licensing before redistribution.

Use original procedural models whenever possible.

## 16. Testing Requirements

Implement automated tests for:

- TOML syntax.
- Manifest structure.
- Asset references.
- Model hierarchy.
- Required model components.
- Duplicate identifiers.
- Missing dependencies.
- Invalid configuration values.
- Package structure.
- Installation and uninstallation.

Maintain manual in-game test cases for:

- Vehicle attachment.
- Vehicle detachment.
- Forward movement.
- Reverse movement.
- Steering.
- Suspension.
- Loading materials.
- Transporting materials.
- Raising the dump bed.
- Opening the tailgate.
- Discharging materials.
- Lowering the dump bed.
- Trailer stability.
- Save and load behavior.
- Multiplayer compatibility.

Never report that an in-game test passed unless it was actually performed and verified.

## 17. Development Roadmap

### Phase 01 — Environment

- Initialize repository.
- Configure remote.
- Create documentation.
- Detect development dependencies.
- Detect Dirt Town installation.

### Phase 02 — Research

- Analyze native trailer configurations.
- Analyze native dump truck configurations.
- Identify hitch definitions.
- Identify articulation definitions.
- Identify hydraulic controls.
- Identify material container definitions.
- Identify dumping behavior.
- Document verified configuration properties.

### Phase 03 — Minimal Prototype

- Generate simplified chassis.
- Generate four independent wheels.
- Generate drawbar and hitch.
- Configure physical body.
- Configure axles and suspension.
- Validate trailer attachment.

### Phase 04 — Dump Mechanism

- Generate independent dump bed.
- Generate tailgate.
- Configure articulation.
- Implement raising and lowering.
- Implement hydraulic visual movement.

### Phase 05 — Materials

- Implement material container.
- Validate loading.
- Validate material transportation.
- Validate material weight.
- Validate dumping.
- Validate terrain interaction.

### Phase 06 — Visual Quality

- Refine geometry.
- Add materials.
- Add textures.
- Add lights.
- Add hydraulic details.
- Add mudguards.
- Add mechanical details.

### Phase 07 — Distribution

- Implement automated packaging.
- Implement installation and uninstallation.
- Generate documentation.
- Validate release package.
- Create release version.
- Prepare Steam Workshop publication.

## 18. Agent Behavior

Act as an autonomous software engineer and technical game mod developer.

- Inspect existing files before creating new ones.
- Preserve existing project instructions.
- Reuse compatible tools from previous projects when appropriate.
- Prioritize working implementations.
- Avoid unnecessary architecture and dependencies.
- Do not invent game-specific behavior.
- Document technical discoveries.
- Maintain the roadmap and changelog.
- Execute tests whenever possible.
- Commit and push each modified file independently.
- Continue implementation without requesting confirmation for routine development operations.
- Report genuine blockers and unsupported features.
- Never claim successful installation or testing without verification.

## 19. Definition of Done

The initial release is complete when:

- The trailer appears in Dirt Town.
- It can be spawned independently.
- It can attach to a compatible vehicle.
- It can be transported safely.
- Its wheels and suspension function correctly.
- It can receive native loose materials.
- It can transport those materials.
- Its dump bed can be raised and lowered.
- Its tailgate behaves correctly.
- Materials can be discharged onto the terrain.
- The mod can be installed and uninstalled safely.
- Documentation is complete.
- All project files are committed.
- All commits are synchronized with the remote repository.

## 20. Initial Execution

Immediately begin by inspecting the repository, installed tools, previous Toyota Bandeirante project and available Dirt Town files.

Identify the native implementation of dump trucks and trailers.

Create a technical report containing verified configuration fields for:

- Hitch.
- Axles.
- Physical bodies.
- Articulations.
- Hydraulics.
- Material containers.
- Material discharge.
- Implement controls.

Then implement the smallest functional trailer prototype possible.

Prioritize validating attachment, material loading and dumping before spending time on visual refinement.


## 9.1. Native Tire Physics and Terrain Interaction

The trailer must reproduce the physical tire behavior of the vanilla Dirt Town dump trailer.

The vanilla dump trailer must be used as the primary technical reference for wheel configuration, tire physics, suspension and terrain interaction.

Visual similarity alone is not sufficient. The custom trailer must participate in the same native physics and terrain simulation systems as vanilla equipment.

### Reference Analysis

Before implementing custom wheels, inspect the vanilla dump trailer and identify:

- Wheel configuration.
- Axle configuration.
- Tire physical properties.
- Suspension configuration.
- Terrain deformation behavior.
- Weight distribution.
- Wheel collision geometry.
- Visual wheel deformation.
- Wheel rigging and synchronization.
- Rolling resistance.
- Material-dependent traction.
- Loaded and unloaded behavior.

Document the original configuration values, their units and their observed effects.

Do not assume that passenger vehicle tire configurations are suitable for a dump trailer.

### Tire Physics

Investigate and reproduce the native implementation of:

- Tire radius.
- Tire width.
- Tire mass.
- Tire pressure.
- Tire stiffness.
- Tire damping.
- Longitudinal friction.
- Lateral friction.
- Rolling resistance.
- Terrain compaction.
- Tire penetration into deformable terrain.
- Contact area.
- Wheel slip.
- Lateral sliding.
- Load-dependent deformation.
- Load-dependent rolling resistance.

Use only configuration properties supported by the game.

### Terrain Interaction

The trailer tires must interact with the native terrain simulation.

Where supported by vanilla equipment, the tires must:

- Create tracks on deformable terrain.
- Compress loose materials.
- Sink into soft ground.
- React to terrain irregularities.
- Experience increased resistance on soft terrain.
- React to different material types.
- Transfer the trailer's weight to the terrain.
- Produce different terrain deformation when loaded and unloaded.
- Follow existing wheel tracks.

Do not implement terrain interaction using decorative textures, decals or purely visual effects as a replacement for native simulation.

### Suspension and Axles

Reproduce the vanilla dump trailer suspension and axle behavior.

Investigate:

- Axle mounting type.
- Suspension minimum and maximum travel.
- Suspension frequency.
- Suspension damping.
- Independent wheel movement.
- Axle load distribution.
- Wheel contact with irregular surfaces.
- Suspension compression under payload.
- Suspension recovery after unloading.

The trailer must remain stable while traveling across irregular and deformable terrain.

Do not implement rigid or decorative wheels that fail to participate in the native suspension system.

### Dynamic Payload Physics

Material loading must influence the trailer's physical behavior according to the native implementation.

Validate changes in:

- Total vehicle mass.
- Center of gravity.
- Axle load.
- Suspension compression.
- Tire deformation.
- Terrain compaction.
- Rolling resistance.
- Required towing force.
- Braking behavior.
- Lateral stability.
- Rollover tendency.

The trailer must respond differently when empty, partially loaded and fully loaded.

Dumping materials must reduce the physical payload according to the native material system.

### Wheel Rigging

Each wheel must have an independently identifiable model component.

Ensure synchronization between the native physics simulation and the visual representation of each wheel.

Validate:

- Wheel rotation.
- Wheel positioning.
- Suspension displacement.
- Rotation axis.
- Object origin.
- Model scale.
- Wheel radius consistency.
- Visual tire deformation, where supported.

Do not implement visual wheel rotation independently of native wheel physics.

### Vanilla Configuration Baseline

Initially, reproduce the verified wheel, tire, axle and suspension configuration of the vanilla dump trailer as closely as possible.

Only adjust parameters after establishing a functional baseline.

Record every deviation from the vanilla reference, including:

- Original value.
- Modified value.
- Reason for modification.
- Expected behavior.
- Observed behavior.
- Test results.

Do not introduce arbitrary physics values to compensate for incorrect model geometry, rigging or configuration.

### Comparative Testing

Test the custom trailer against the vanilla dump trailer under equivalent conditions.

Required scenarios:

1. Empty trailer on flat terrain.
2. Fully loaded trailer on flat terrain.
3. Empty trailer on soft terrain.
4. Fully loaded trailer on soft terrain.
5. Driving through existing wheel tracks.
6. Crossing uneven terrain.
7. Crossing obstacles.
8. Driving uphill.
9. Driving downhill.
10. Turning under maximum payload.
11. Reversing under maximum payload.
12. Braking under maximum payload.
13. Dumping materials on flat terrain.
14. Dumping materials on uneven terrain.
15. Suspension recovery after unloading.
16. Wheel behavior after saving and loading.
17. Multiplayer physics synchronization, where supported.

Record differences between the vanilla and custom implementations.

### Technical Documentation

Create and maintain the following documentation:

- `docs/TIRE_PHYSICS.md`
- `docs/TERRAIN_INTERACTION.md`
- `docs/VANILLA_REFERENCE.md`

Include verified configuration properties, reference values, implementation decisions, limitations and comparative test results.

Follow the repository's mandatory Git workflow: one file per semantic commit, followed immediately by a push.

### Acceptance Criteria

The tire physics implementation is complete only when:

- All wheels participate in native physics.
- Wheels rotate correctly during movement.
- Suspension responds to terrain irregularities.
- Payload influences suspension and tire behavior.
- Tires interact with deformable terrain.
- Rolling resistance behaves consistently with vanilla equipment.
- Loaded and unloaded behavior is physically distinguishable.
- Wheel meshes remain synchronized with physical wheels.
- Dumping materials correctly changes the trailer's physical load.
- No decorative implementation replaces supported native physics.
- Comparative in-game tests have been performed and documented.

Any unsupported native feature must be explicitly documented rather than silently approximated or falsely reported as implemented.