#!/bin/sh
# aorte benchmark harness. Builds the Blood benches, the two startup baselines
# and the clap competitor (clap is built here only, never by CI), then runs
# every measurement. Usage: sh bench/run.sh [OUT_DIR]
set -eu
export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_TOOLCHAIN=local
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-/tmp/aorte-bench}
mkdir -p "$OUT"
cd "$ROOT"
uptime
blood build bench.main -o "$OUT/aorte_bench"
blood build bench.startup_aorte.main -o "$OUT/startup_aorte"
blood build bench.startup_std.main -o "$OUT/startup_std"
CARGO_TARGET_DIR="$OUT/clap-target" cargo build --release --locked \
    --manifest-path bench/competitors/clap/Cargo.toml
cp "$OUT/clap-target/release/aorte-bench-ping" "$OUT/startup_clap"
echo "== in-process (5 runs, min) =="
i=0
while [ "$i" -lt 5 ]; do
    "$OUT/aorte_bench"
    i=$((i + 1))
done | python3 bench/collect.py
echo "== clap in-process (5 runs, min) =="
i=0
while [ "$i" -lt 5 ]; do
    "$OUT/startup_clap" --bench 50000
    i=$((i + 1))
done | python3 bench/collect.py
echo "== process wall clock (100 runs) =="
python3 bench/measure.py --label startup_aorte_version -- "$OUT/startup_aorte" --version
python3 bench/measure.py --label startup_std_version -- "$OUT/startup_std" --version
python3 bench/measure.py --label startup_clap_version -- "$OUT/startup_clap" --version
python3 bench/measure.py --label parse_aorte_3tok -- "$OUT/startup_aorte" -n 2 --tls
python3 bench/measure.py --label parse_std_3tok -- "$OUT/startup_std" -n 2 --tls
python3 bench/measure.py --label parse_clap_3tok -- "$OUT/startup_clap" -n 2 --tls
echo "== binary size (bytes) =="
python3 -c 'import os, sys
for p in sys.argv[1:]:
    print(os.path.basename(p), os.path.getsize(p))' \
    "$OUT/startup_aorte" "$OUT/startup_std" "$OUT/startup_clap"
