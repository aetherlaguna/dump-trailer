# Vanilla Trailer Reference

## Verified on the installed build

The local game log reports Dirt Town 0.2.0, Steam public build 27366926 (25c710534b58). Using the [read-only archive tool](https://github.com/veilednet/DirtTownModLoader/blob/main/tools/dt_files.py), inspect `machines/tipping_trailer.toml`, `machines/trailers.toml`, and `machines/bale_trailer.toml` inside `data.pack`.

| Assembly | Stock file and observed settings |
| --- | --- |
| Hitch and frame | `tipping_trailer.toml` has `frame.eye` at (0, 0.55, 4.05), `reach` 0.3, `reach_y` 0.5, and yaw, pitch, and roll limits of 75°, 30°, and 20°. The frame includes drawbar and jack geometry. |
| Wheels and suspension | `wheels.radius` 0.43, `width` 0.40, `track` 1.75, and `axle_z` at +0.50 and −0.50. The tandem uses `bogie_rate` 0.6, `bogie_max_deg` 20, and `brake_torque` 3000. |
| Tire and soil baseline | `trailers.toml` contains `mount = "tyre"`, `tyre_freq` 2.0, `tyre_damping` 0.5, `tyre_pressure` 120, `friction` 1.0, `shear_gain` 5, and `soil.rolling_resistance` 0.03. These are raw values. Units for pressure and the soil settings need confirmation. |
| Bed and ram | The stock `bed` defines its hinge, floor, rails, and wall thickness. It tips to 50°, with `tip_rate_deg` 3.5 and `tip_torque` 250000. The `ram` has frame and bed pins and six stages. |
| Tailgate | The stock `tailgate` defines a hinge, a 2° latch threshold, and a 100° opening limit. |
| Registration | The stock `trailers.toml` lists the built-in tipping trailer in `trailer.files`. The stock configuration uses dedicated sections and references its own mesh. |

The stock config does not explicitly name a separate material container or discharge control. Installed native format 2 dump-truck examples use a hopper body shape, a hinged bed, ram input, a container linked to the bed, and a tailgate. The [format 2 checker](https://github.com/veilednet/DirtTownModLoader/blob/main/tools/dt_check.py) recognizes these structures. That establishes the truck configuration pattern. Trailer-side receipt of tow-vehicle inputs and standalone registration remain to be verified in the game.

## Original blockout

Run `py -B tools/generate_model.py dump_trailer.obj` and import the OBJ into Blender with Y up and Z forward. The chassis, bed, tailgate, and four wheels use separate object names. The wheel centres and hitch/hinge locations use the stock layout as a rigging baseline. The blockout is freshly generated geometry and uses no assets from the FS25 archive or game installation. OBJ stores geometry in shared coordinates. Set the object origins to the hinge or axle centres when rigging.

## Runtime acceptance

After packaging, check that a clean profile can list and spawn the trailer, then hitch it, tow it in both directions, and cycle the jack. Load a known amount of loose material, compare empty and loaded handling with the vanilla trailer, test tipping and tailgate movement, and confirm the material reaches the terrain. Reload the site and verify hitch, load, and bed state. These are pending game tests.
