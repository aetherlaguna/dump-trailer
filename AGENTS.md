# Repository Guidelines

## Project Structure

This Windows mod adds a towable dump trailer to Dirt Town. Use the game's native hitch, suspension, hydraulics, and loose-material systems. Start with attachment, loading, and dumping before refining the model.

Read [AGENDS.md](AGENDS.md) for the project brief and proposed layout. The FS25 reference archive lives in `reference-truck-funcionality/`. As implementation starts, put trailer configuration, physics, rigging, and scripts under `src/`, Blender sources under `assets/blender/`, build helpers under `tools/`, automated checks under `tests/`, and findings under `docs/`.

## Development Workflow

Use Python, Blender, Dirt Town, and Dirt Town Mod Loader. The build and validation scripts are still planned. Generate the Blender model, export GLB, and verify that the converter supports GLB input and Dirt Town native mesh output. Pair the converted meshes with TOML configuration, validate the package, and install a working copy in the game's mod directory. Preserve the original game files and verify asset licenses before redistribution.

## Coding and Naming

Use four spaces for Python indentation and descriptive snake_case names, following planned filenames such as `generate_model.py`. Give the chassis, bed, tailgate, and wheels distinct Blender object names. Keep names synchronized with rigging and configuration references.

## Testing

Add automated checks for TOML, manifests, asset references, model hierarchy, unique identifiers, and package installation and removal. In Dirt Town, verify hitching, towing, suspension, loading, tipping, tailgate operation, and discharge. Compare empty and loaded handling with the vanilla dump trailer. Record the game version, reproduction steps, expected behavior, and observed results.

## Commits and Pull Requests

Follow the project brief's Conventional Commits format, for example `feat: implement procedural trailer model`. Stage one file per commit and check it with `git diff --cached --name-only`. Push and verify each commit before starting the next. In pull requests, describe the change, link relevant issues, list the checks performed, and include screenshots for visual changes.
