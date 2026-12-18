# leo_ad5m - personal Z-Mod plugin for Leo's AD5M

Stock AD5M electronics, Z-Mod 1.7, HelixScreen with the stock screen off, Conch hotend.
This plugin edits no Z-Mod files, so Z-Mod updates keep working. `DISABLE_PLUGIN name=leo_ad5m` removes it completely.

## What it does
| # | Change | Where |
|---|--------|-------|
| 1 | `max_accel` 5000 (Z-Mod base ships 5900); `minimum_cruise_ratio` 0.5 | `[printer]` |
| 2 | Bed heat-soak before homing and mesh when the bed target is 90 °C or higher (10 min default; skipped if the bed is already hot) | `_USER_PREPARE_PRINT` (Z-Mod's official hook) |
| 3 | GMF-style `PRINT_START` / `PRINT_END` that call Z-Mod's `START_PRINT` / `END_PRINT`, so fleet slicer G-code works here | macros |
| 4 | `LEO_HEALTH`: alias for `GOD_HEALTH` | macro |
| 5 | **GMF-lite** (`gmf_lite.cfg`): 7 GMF 5.6 features with the same command names | see below |
| 6 | **Shake&Tune, split mode** (`shaketune.cfg`, `leo_st.sh`, `tools/st_graphs.py`): all 5 S&T tests, recorded on the printer, graphed on a PC | see below |

## GMF-lite commands (`gmf_lite.cfg`)
| Command | What it does on the AD5M |
|---|---|
| `GOD_MODE NAME=QUALITY\|PRODUCTION\|SPEED\|SILENT\|CALIBRATION\|BENCHMARK\|DEFAULT` (+ `MODE_*`) | Sets velocity/accel/SCV. Caps scaled to the AD5M: 300/3500, 400/4500, 500/5000, 180/2500, 250/3000, 600/6000 (BENCHMARK warns: above the 5000 ceiling). `DEFAULT` = printer.cfg values. Persists into the print; Orca's per-feature accel still applies. |
| `GOD_MATERIAL MATERIAL=… [NOZZLE= BED= PA= QUIET=1]` | Sets the active material from the table (9 materials). ABS nozzle 275 °C from your temp tower; other values are GMF's. |
| `GOD_MATERIAL_APPLY [HEAT=1 WAIT=0 FORCE_PA=0]` | Exhaust fan (`chamber_fan`), heat, and PA if enabled. |
| `PREHEAT_PRO MATERIAL=… [BED= HOTEND=]` | Bed to print temp, hotend to a no-ooze preheat temp, exhaust per material. |
| `PRINT_START … MATERIAL=ABS` | Now records the active material (and applies PA if enabled). |
| `GOD_COUNTERS` / `GOD_COUNTER_RESET RESET=PRINTS\|SOAKS\|SERVICE\|PID\|ALL` | Completed prints, heat-soaks, service sessions, PID runs. Kept in memory; written to `variables.cfg` as `leo_*` **only at print end or on reset**, never mid-print. |
| `SERVICE_MODE [PARK=1 COOL=1]` / `SERVICE_DONE [RESTORE_HEAT=0]` | Blocked while printing. Filament sensors off, heaters off, homes if needed, bed lowered to Z150 at centre, idle timeout 12 h, LED on. |
| `PID_BED_PRO [TEMP=110 SOAK=120]` / `PID_HOTEND_PRO [TEMP=275 FAN=0.5]` / `PID_ALL_PRO` | PID at print position with bed soak or part-fan load. You run SAVE_CONFIG. |
| `GOD_STATUS` / `GMF_STATUS_JSON` / `GOD_FLEET_STATUS` (GMF's `STATUS` is a built-in Klipper command, so here it is `GOD_STATUS`) | Same dashboard, JSON keys and fleet line as the rest of the fleet. Profile ID `AD5M_ZMOD`. |
| `GOD_HEALTH` | `GOD_STATUS` + Z-Mod `MEM`. |
| `GOD_DOCTOR` | AD5M/Z-Mod audit: accel cap, input shaper, counter storage, Klipper 13 vs 14, WEB_SCREEN, swap/NICE, heater safety margin, nozzle size, max_temp vs materials. No motion, no heat. |

Settings live at the top of `_GOD_SETTINGS` in `gmf_lite.cfg`: `nozzle_size`, motion caps, `material_table`, `use_material_pa` (0 = Orca owns PA, the default), `service_x/y/z`.

Not included on purpose:
- **Input shaper values.** The SAVE_CONFIG block in `printer.cfg` already holds them (MZV X 47.8 Hz / Y 45.8 Hz) and overrides everything else.
- **Full GMF.** It redefines `START_PRINT`, `END_PRINT`, `PAUSE`, `RESUME`, `CANCEL_PRINT` and `M600`, which would replace Z-Mod's versions (load-cell tare, ZCONTROL, KAMP, MD5). It also adds about 116 macros to a host that is already short on RAM. Use GMF's `AD5M_FK` profile after the Manta/EBB36 rebuild.

## Z-Mod 1.7.8 notes (checked 2026-12-18)
- **Compatible.** Every Z-Mod hook and variable this plugin uses is unchanged: `_USER_PREPARE_PRINT`, `_USER_END_PRINT`, `_START_PRINT.zbed_temp`, `MEM`, `LED_ON`, `[gcode_shell_command]`, and the plugin folder path.
- **CANCEL (new Klipper only):** it turns heaters off at once and interrupts temperature waits, but not ordinary macro pauses. The heat-soak now runs in 30 s steps that stop once the bed heater is off, so a cancel takes effect within 30 s instead of after the full soak.
- **New `_BEFORE_CANCEL_PRINT` hook:** leo_ad5m uses it to count cancelled prints (`GOD_COUNTERS`). If you add another plugin that also defines this hook, whichever loads last wins.
- **`PRINT_START` passthrough** now also forwards `FORCE_LEVELING`, `FORCE_KAMP`, `INTERNAL` and `EXTERNAL`. `SKIP_LEVELING` was removed from Z-Mod and isn't forwarded.
- **Klipper version:** `klipper13 = 1` migrates to `klippernew = 1` (Klipper 14) automatically when Z-Mod updates. `GOD_DOCTOR` now tells the three states apart: Klipper 14, Klipper 13, and stock Klipper 11.
- **Spaghetti plugin (new in 1.7.8):** needs at least 200 MiB RAM. It won't fit on a stock 128 MB AD5M.

## Shake&Tune (split mode)
Shake&Tune can't run on the AD5M itself: it needs numpy 2 and matplotlib inside Klipper, and the board has 128 MB RAM (Z-Mod's own belt graph needs 256 MB). So the printer only **records** raw accelerometer data, using stock Klipper commands, and files it under the names S&T expects. S&T's official command-line tool then draws the graphs on your PC. The graphs are identical to the ones S&T would produce running on the printer.

| On the printer (same names/params as S&T) | Graph you get |
|---|---|
| `COMPARE_BELTS_RESPONSES [FREQ_START FREQ_END HZ_PER_SEC ACCEL_PER_HZ MAX_SCALE]` | Belt A/B comparison, similarity %, mechanical health |
| `AXES_SHAPER_CALIBRATION [AXIS=all\|x\|y SCV MAX_SMOOTHING ...]` | Input shaper per axis with filter recommendations |
| `CREATE_VIBRATIONS_PROFILE [SIZE=100 Z_HEIGHT=20 MAX_SPEED=200 SPEED_INCREMENT=2 ACCEL=3000]` | Vibrations vs speed and direction; speeds to avoid in Orca |
| `EXCITATE_AXIS_AT_FREQ FREQUENCY= [DURATION=30 AXIS=x\|y\|a\|b CREATE_GRAPH=0\|1]` | Shake at one frequency to find a rattling part; with `CREATE_GRAPH=1`, a static-frequency graph |
| `AXES_MAP_CALIBRATION [Z_HEIGHT SPEED ACCEL]` | Accelerometer `axes_map` check (X/Y only, see limits) |
| `ST_CLEAN` | Deletes leftover raw CSVs from `/tmp` (they use RAM) |

Each test homes if needed, refuses to run during a print, and restores your speed limits and input shaper afterwards. It leaves one file: **Configuration → `mod_data` → `shaketune` → `<test>_<date>.tar.gz`**.

**One-time PC setup** (Windows/Linux/macOS, Python 3.10–3.13):
```sh
git clone https://github.com/Klipper3d/klipper.git
git clone https://github.com/Frix-x/klippain-shaketune.git
python -m pip install -r klippain-shaketune/requirements.txt
```
Use S&T's pinned versions. With the newest numpy (2.5), S&T crashes on the static-frequency and vibrations graphs because `np.trapz` was removed.

**Make the graphs:**
```sh
python tools/st_graphs.py belts_20261203_101500.tar.gz --st klippain-shaketune --klipper klipper
```
The PNGs are written next to the .tar.gz (or use `--out DIR`). You can pass several archives at once.

**Limits and notes**
- **Axes map:** the AD5M's Z move lowers the bed rather than the toolhead, so the accelerometer on the toolhead sees no Z motion. Only the X/Y part of that graph means anything.
- **Static frequency:** Klipper has no fixed-frequency mode, so the test holds a ±1 Hz window around `FREQUENCY` for `DURATION` seconds.
- **Raw data size:** a belt or shaper run is about 15–20 MB of CSV per axis. It briefly sits in `/tmp` before the helper moves it to eMMC and compresses it. Keep `USE_SWAP=1` and don't run tests while printing (the macros block this anyway).
- **Install path:** the helper is called at `/opt/config/mod_data/plugins/leo_ad5m/leo_st.sh`. If you install the plugin under a different folder name, edit `[gcode_shell_command leo_st]` in `shaketune.cfg`.
- **Vibrations profile:** S&T's default of 2 angles × 100 speeds makes 200 short recordings. It takes a while, and that is normal.

## Commands
- `LEO_SOAK MINUTES=20` sets the soak time for the next print only (`0` = no soak). The soak runs in 30 s steps and stops early if the print is cancelled.
- `PRINT_START BED=100 EXTRUDER=270 SOAK=15` uses GMF-style parameters. `CHAMBER`, `CHANNEL`, `SPOOL_ID` and `MESH_MIN/MAX` are ignored, with a message.
- `LEO_HEALTH` shows the resource report.
- To change the defaults, edit `variable_soak_min_bed` / `variable_soak_minutes` in `leo_ad5m.cfg`.

With Z-Mod's CANCEL (Klipper 14), a cancel during a soak takes effect within 30 s. On older Klipper, the cancel waits until the soak finishes.

## Install
Source: https://github.com/Flam723/AD5M_ZMOD_Plugin. On the printer the plugin is named `leo_ad5m`: that folder name is what `ENABLE_PLUGIN` uses.

**Option A - git clone (gets Moonraker updates).** Over SSH on the printer (Z-Mod: `ZSSH_ON`):
```sh
git clone https://github.com/Flam723/AD5M_ZMOD_Plugin.git /root/printer_data/config/mod_data/plugins/leo_ad5m
```
Then add this to `mod_data/user.moonraker.conf` and restart Moonraker:
```ini
[update_manager leo_ad5m]
type: git_repo
channel: dev
path: /root/printer_data/config/mod_data/plugins/leo_ad5m
origin: https://github.com/Flam723/AD5M_ZMOD_Plugin.git
is_system_service: False
primary_branch: main
```

**Option B - upload (no auto-updates).** In Fluidd, go to Configuration → `mod_data` → `plugins`, create a folder `leo_ad5m`, and upload `leo_ad5m.cfg`, `gmf_lite.cfg`, `shaketune.cfg`, `leo_st.sh`, `install.sh` and `uninstall.sh` into it.

Then, for either option:
1. Console: `ENABLE_PLUGIN name=leo_ad5m`. Klipper restarts.
2. Check: `GOD_DOCTOR`. Every line should be PASS except the items listed under "Items in your printer.cfg", and the Klipper/WEB_SCREEN lines until you've done the steps below.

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
