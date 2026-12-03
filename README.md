# leo_ad5m - personal Z-Mod plugin for Leo's AD5M

Stock AD5M electronics, Z-Mod 1.7, HelixScreen with the stock screen off, Conch hotend.
This plugin edits no Z-Mod files, so Z-Mod updates keep working. `DISABLE_PLUGIN name=leo_ad5m` removes it completely.

## What it does
| # | Change | Where |
|---|--------|-------|
| 1 | `max_accel` 5000 (Z-Mod base ships 5900); `minimum_cruise_ratio` 0.5 | `[printer]` |
| 2 | Bed heat-soak before homing and mesh when the bed target is 90 °C or higher (10 min default; skipped if the bed is already hot) | `_USER_PREPARE_PRINT` (Z-Mod's official hook) |
| 3 | GMF-style `PRINT_START` / `PRINT_END` that call Z-Mod's `START_PRINT` / `END_PRINT`, so fleet slicer G-code works here | macros |
| 4 | `LEO_HEALTH`: memory/swap report plus the current motion limits | macro |

Not included on purpose:
- **Input shaper values.** The SAVE_CONFIG block in `printer.cfg` already holds them (MZV X 47.8 Hz / Y 45.8 Hz) and overrides everything else.
- **Full GMF.** It redefines `START_PRINT`, `END_PRINT`, `PAUSE`, `RESUME`, `CANCEL_PRINT` and `M600`, which would replace Z-Mod's versions (load-cell tare, ZCONTROL, KAMP, MD5). It also adds about 116 macros to a host that is already short on RAM. Use GMF's `AD5M_FK` profile after the Manta/EBB36 rebuild.

## Commands
- `LEO_SOAK MINUTES=20` sets the soak time for the next print only (`0` = no soak).
- `PRINT_START BED=100 EXTRUDER=270 SOAK=15` uses GMF-style parameters. `CHAMBER`, `CHANNEL`, `SPOOL_ID` and `MESH_MIN/MAX` are ignored, with a message.
- `LEO_HEALTH` shows the resource report.
- To change the defaults, edit `variable_soak_min_bed` / `variable_soak_minutes` in `leo_ad5m.cfg`.

A soak blocks the G-code queue, so a cancel takes effect once the soak finishes.

## Install
1. In Fluidd, go to Configuration → `mod_data` → `plugins`. Create a folder `leo_ad5m` and upload all the files from this folder into it.
2. Console: `ENABLE_PLUGIN name=leo_ad5m`. Klipper restarts.
3. Check: `LEO_HEALTH` should show `max_accel=5000`.

Optional, to get Moonraker updates: push this folder to a **public** GitHub repo and add the section below to `mod_data/user.moonraker.conf`. A *private* repo won't work, because the printer has no GitHub credentials to pull it with.
```ini
[update_manager leo_ad5m]
type: git_repo
channel: dev
path: /root/printer_data/config/mod_data/plugins/leo_ad5m
origin: https://github.com/Flam723/leo_ad5m.git
is_system_service: False
primary_branch: main
```

## Timer too close / memory / CPU: do these in order
1. **Update Z-Mod and klippy** in the Update Manager. You're on 1.7.6-30. Z-Mod's changelog for 1.7.7 lists, for AD5M: an upgrade from Klipper 13 to Klipper 14, a larger motion-planning buffer "to reduce the risk of `Timer too close`", wider homing/probe timing margins, and GuppyScreen RAM cut in half. After the update, `klipper13` in `variables.cfg` should change to `klippernew`.
2. Run `MEM` (or `LEO_HEALTH`) at idle and during a print, and note RAM and swap.
3. `SAVE_ZMOD_DATA WEB_SCREEN=0`. Your config has it at 1, which streams the screen as a camera. You use HelixScreen and the web UI, so this is probably wasted CPU. Measure again afterward.
4. Keep `USE_SWAP=1`. It's already on, and Z-Mod lists swap being off as one cause of Timer too close.
5. Only if errors continue: `SAVE_ZMOD_DATA NICE=25` (default 20). Z-Mod warns that higher values can disconnect Moonraker and the camera.
6. On the slicer side, Z-Mod lists fuzzy skin and very large object-exclusion lists as CPU loads that cause Timer too close.

## Items in your printer.cfg (not changed by this plugin)
- `[verify_heater extruder] max_error: 290 / check_gain_time: 200`. This is FlashForge's stock value and is about 2.4× looser than Klipper's default thermal-runaway limit of 120. Optional tightening: `max_error: 120`, then test a cold heat-up to 275 °C before trusting it.
- `nozzle_diameter: 0.400`, but you run a 0.6 mm nozzle. It has no effect right now because `max_extrude_cross_section: 1000` overrides what it controls, but it's worth correcting.
- `user.cfg` has commented-out shaper lines (46.4 / 48.4) that don't match the live values. Delete them so they don't cause confusion later.
