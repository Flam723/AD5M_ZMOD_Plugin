#!/bin/sh
# leo_st.sh - Shake&Tune data collector for the AD5M (leo_ad5m plugin).
# The printer only RECORDS raw accelerometer CSVs. Graphs are made on a PC with
# Shake&Tune's CLI (tools/st_graphs.py) - the AD5M's 128 MB RAM can't run S&T itself.
#
#   leo_st.sh start <type>        new run folder mod_data/shaketune/<type>_<date>
#   leo_st.sh meta k=v [k=v ...]  append test parameters to meta.txt
#   leo_st.sh grab <name>         move the newest /tmp CSV for <name> into the run as <name>.csv
#   leo_st.sh finish              pack the run as <run>.tar(.gz) and remove the folder
#   leo_st.sh clean               delete leftover raw CSVs in /tmp (frees RAM)

HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$(cd "$HERE/../.." && pwd)/shaketune     # .../mod_data/shaketune
CUR=/tmp/leo_st_current

die() { echo "leo_st: $*"; sleep 1; exit 1; }

case "$1" in
  start)
    [ -n "$2" ] || die "start needs a type"
    mkdir -p "$OUT" || die "cannot create $OUT"
    RUN="$OUT/$2_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$RUN" || die "cannot create $RUN"
    echo "$RUN" > "$CUR"
    echo "type=$2" > "$RUN/meta.txt"
    echo "leo_st: run folder $RUN"
    ;;
  meta)
    [ -f "$CUR" ] || die "no active run"
    RUN=$(cat "$CUR"); shift
    for kv in "$@"; do echo "$kv" >> "$RUN/meta.txt"; done
    ;;
  grab)
    [ -f "$CUR" ] || die "no active run"
    [ -n "$2" ] || die "grab needs a name"
    RUN=$(cat "$CUR"); NAME="$2"
    # Klipper writes the CSV from a background thread: wait up to 30 s for it to appear and stop growing.
    # Whole seconds only: the AD5M BusyBox sleep is a shell builtin and a fractional value kills the script.
    i=0; F=""; LAST=-1
    while [ $i -lt 30 ]; do
      F=$(ls -t /tmp/raw_data_*_"$NAME".csv /tmp/*-"$NAME".csv 2>/dev/null | head -n 1)
      if [ -n "$F" ]; then
        SZ=$(wc -c < "$F")
        [ "$SZ" -gt 0 ] && [ "$SZ" = "$LAST" ] && break
        LAST=$SZ
      fi
      sleep 1; i=$((i + 1))
    done
    [ -n "$F" ] || die "no CSV found for $NAME in /tmp"
    mv "$F" "$RUN/$NAME.csv" || die "move failed for $F"
    echo "leo_st: saved $NAME.csv"
    ;;
  finish)
    [ -f "$CUR" ] || die "no active run"
    RUN=$(cat "$CUR"); BASE=$(basename "$RUN")
    # BusyBox tar on the AD5M has no -z: write a plain tar, then gzip it if gzip works
    tar -cf "$OUT/$BASE.tar" -C "$OUT" "$BASE" || die "tar failed - data kept in $RUN"
    FILE="$BASE.tar"
    if gzip -f "$OUT/$BASE.tar" 2>/dev/null && [ -f "$OUT/$BASE.tar.gz" ]; then
      FILE="$BASE.tar.gz"
    fi
    rm -rf "$RUN" "$CUR"
    sync
    echo "leo_st: data ready - Configuration > mod_data > shaketune > $FILE"
    ;;
  trace)
    # Run another action with shell tracing, output kept in mod_data/shaketune/leo_st_trace.log
    mkdir -p "$OUT"; shift
    sh -x "$0" "$@" > "$OUT/leo_st_trace.log" 2>&1
    echo "leo_st: trace exit=$? -> mod_data/shaketune/leo_st_trace.log"
    ;;
  diag)
    # Read-only: show what this script sees on the printer
    echo "leo_st diag: shell=$0 pid=$$ uid=$(id -u 2>/dev/null) here=$HERE out=$OUT"
    echo "cur=$(cat "$CUR" 2>/dev/null)"
    echo "tools: tar=$(command -v tar) gzip=$(command -v gzip) wc=$(command -v wc) ls=$(command -v ls) sleep=$(command -v sleep)"
    echo "/tmp csv files:"; ls -la /tmp/*.csv 2>&1 | head -n 20
    echo "df /tmp:"; df -k /tmp 2>&1 | tail -n 1
    N="${2:-axis_X}"
    echo "grab $N would match:"; ls -t /tmp/raw_data_*_"$N".csv /tmp/*-"$N".csv 2>&1 | head -n 5
    ;;
  clean)
    rm -f /tmp/raw_data_*.csv /tmp/adxl345-*.csv "$CUR"
    echo "leo_st: /tmp cleaned"
    ;;
  *)
    die "usage: start|meta|grab|finish|clean|diag|trace"
    ;;
esac
# Z-Mod's RUN_SHELL_COMMAND stops reading output the moment the script exits;
# a short pause makes sure the messages above reach the console.
sleep 1
