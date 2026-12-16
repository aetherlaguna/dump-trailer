# Dirt Town Dump Trailer

This test package gives the stock tipping trailer an original chassis, bed, tailgate, and wheel model. It uses the stock trailer's hitch, tandem suspension, tipping and discharge systems. The trailer keeps its existing name and catalog entry.

## Install for local testing

The test package targets public build `25c710534b58` with Dirt Town Mod Loader 4.0 or later. Run this from the repository with Python 3.11 or newer, passing the loader's `mods` directory beside `dirttown.exe`.

```powershell
py -B tools/build_test_mod.py 'D:\SteamLibrary\steamapps\common\Dirt Town\mods'
```

Restart Dirt Town so the loader registers the package. In `mods/modloader.log`, check that `machines/tipping_trailer.toml` was edited. Use the stock tipping trailer at the station and test hitching, towing, loading, tipping and lowering, and the tailgate. The [vanilla reference](docs/VANILLA_REFERENCE.md) lists the baseline and suggested comparisons.

To disable the test package, rename its folder to `_aetherlaguna_dump_trailer` and restart the game.

The test package changes the stock trailer's mesh reference through the loader. It has no separate shop entry. The FS25 reference ZIP stays local and is not needed to build or run the mod.
