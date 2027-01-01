#!/bin/sh
# Test hardening lane: runs the full Blood test suite under AddressSanitizer
# and UndefinedBehaviorSanitizer, and in the optimised release profile.
# Usage: sh tools/sanitize.sh [--release] [--release-test]
#   --release       run the sanitizer lanes in the release profile (slow)
#   --release-test  also run the plain optimised suite (blood test --release)
set -eu
export PATH="$HOME/.blood/bin:$PATH"
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
EXTRA=""
RELEASE_TEST=""
for arg in "$@"; do
    case "$arg" in
        --release) EXTRA="--release" ;;
        --release-test) RELEASE_TEST=1 ;;
        *) echo "usage: sh tools/sanitize.sh [--release] [--release-test]" >&2; exit 2 ;;
    esac
done
blood --version
blood test --asan $EXTRA
blood test --ubsan $EXTRA
if [ -n "$RELEASE_TEST" ]; then
    blood test --release
fi
