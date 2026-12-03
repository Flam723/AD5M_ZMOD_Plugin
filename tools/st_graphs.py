#!/usr/bin/env python3
"""st_graphs.py - turn an AD5M Shake&Tune run (.tar.gz from mod_data/shaketune) into
Shake&Tune graphs with the official S&T CLI. Runs on any PC (Windows, Linux, macOS).

One-time setup (in a folder of your choice, e.g. C:\\st):
    git clone https://github.com/Klipper3d/klipper.git
    git clone https://github.com/Frix-x/klippain-shaketune.git
    python -m pip install numpy matplotlib zstandard

Use:
    python st_graphs.py belts_20261203_101500.tar.gz --st C:\\st\\klippain-shaketune --klipper C:\\st\\klipper
    (a run folder or several .tar.gz files work too; PNGs go next to each input unless --out is given)
"""
import argparse
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ORDER_AXES = ['X', 'Y', 'Z']


def read_meta(run: Path) -> dict:
    meta = {}
    f = run / 'meta.txt'
    if f.exists():
        for line in f.read_text().splitlines():
            if '=' in line:
                k, v = line.split('=', 1)
                meta[k.strip()] = v.strip()
    return meta


def opt(args, flag, value):
    if value not in (None, ''):
        args += [flag, str(value)]


def build_jobs(run: Path, meta: dict, klipper: Path, out: Path):
    """Return a list of (output_png, cli_args) for this run."""
    t = meta.get('type', '')
    csvs = sorted(run.glob('*.csv'))
    if not csvs:
        raise SystemExit(f'{run}: no CSV files in the run')
    stamp = run.name
    jobs = []
    if t == 'belts':
        a = ['belts', '--kinematics', meta.get('kinematics', 'corexy'), '-k', str(klipper)]
        opt(a, '--accel_per_hz', meta.get('accel_per_hz'))
        opt(a, '--max_scale', meta.get('max_scale'))
        jobs.append((out / f'{stamp}.png', a, [run / 'belt_A.csv', run / 'belt_B.csv']))
    elif t == 'shaper':
        for axis in ['X', 'Y']:
            f = run / f'axis_{axis}.csv'
            if not f.exists():
                continue
            a = ['input_shaper', '-k', str(klipper), '--scv', meta.get('scv', '5')]
            opt(a, '--max_smoothing', meta.get('max_smoothing'))
            opt(a, '--accel_per_hz', meta.get('accel_per_hz'))
            opt(a, '--max_scale', meta.get('max_scale'))
            jobs.append((out / f'{stamp}_{axis}.png', a, [f]))
    elif t == 'staticfreq':
        a = ['static_freq']
        opt(a, '--frequency', meta.get('frequency'))
        opt(a, '--duration', meta.get('duration'))
        opt(a, '--accel_per_hz', meta.get('accel_per_hz'))
        jobs.append((out / f'{stamp}.png', a, csvs))
    elif t == 'axesmap':
        a = ['axes_map', '--accel', meta.get('accel', '1500')]
        if meta.get('axes_map'):
            a.append(f'--axes_map={meta["axes_map"]}')
        files = [run / f'axesmap_{x}.csv' for x in ORDER_AXES]
        jobs.append((out / f'{stamp}.png', a, files))
    elif t == 'vibrations':
        a = ['vibrations', '--kinematics', meta.get('kinematics', 'corexy'), '--accel', meta.get('accel', '3000'),
             '-k', str(klipper)]
        jobs.append((out / f'{stamp}.png', a, csvs))
    else:
        raise SystemExit(f'{run}: unknown test type "{t}" in meta.txt')
    for _, _, files in jobs:
        missing = [str(f) for f in files if not f.exists()]
        if missing:
            raise SystemExit(f'{run}: missing data file(s): {", ".join(missing)}')
    return jobs


def process(src: Path, st: Path, klipper: Path, out_dir: Path | None) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        if src.is_dir():
            run = src
        else:
            with tarfile.open(src) as tf:
                try:
                    tf.extractall(tmp, filter='data')
                except TypeError:  # Python < 3.11.4 has no extraction filters
                    tf.extractall(tmp)
            dirs = [d for d in Path(tmp).iterdir() if d.is_dir()]
            if len(dirs) != 1:
                raise SystemExit(f'{src}: expected one run folder inside the archive')
            run = dirs[0]
        out = (out_dir or (src.parent if src.is_file() else src)).resolve()
        out.mkdir(parents=True, exist_ok=True)
        meta = read_meta(run)
        failures = 0
        for png, args, files in build_jobs(run, meta, klipper, out):
            cmd = [sys.executable, '-m', 'shaketune.cli', args[0], '-o', str(png), *args[1:], *map(str, files)]
            print(f'[{meta.get("type")}] -> {png}')
            r = subprocess.run(cmd, cwd=st)
            if r.returncode != 0 or not png.exists():
                print(f'   FAILED (exit {r.returncode})')
                failures += 1
        return failures


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('inputs', nargs='+', type=Path, help='run .tar.gz file(s) or run folder(s)')
    p.add_argument('--st', type=Path, required=True, help='path to the klippain-shaketune clone')
    p.add_argument('--klipper', type=Path, required=True, help='path to the klipper clone')
    p.add_argument('--out', type=Path, help='output folder for PNGs (default: next to each input)')
    a = p.parse_args()
    if not (a.st / 'shaketune' / 'cli.py').exists():
        raise SystemExit(f'--st {a.st}: shaketune/cli.py not found')
    if not (a.klipper / 'klippy' / 'extras' / 'shaper_calibrate.py').exists():
        raise SystemExit(f'--klipper {a.klipper}: klippy/extras/shaper_calibrate.py not found')
    failures = sum(process(i.resolve(), a.st.resolve(), a.klipper.resolve(), a.out) for i in a.inputs)
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
