#!/bin/sh
# Sanitizer lane: runs the full Blood test suite under AddressSanitizer and
# UndefinedBehaviorSanitizer. Usage: sh tools/sanitize.sh [--release]
set -eu
export PATH="$HOME/.blood/bin:$PATH"
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
EXTRA=""
if [ "${1:-}" = "--release" ]; then
    EXTRA="--release"
fi
blood --version
blood test --asan $EXTRA
blood test --ubsan $EXTRA
