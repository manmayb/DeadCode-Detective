#!/usr/bin/env sh
# Run DeadCode Detective against this repository (dogfooding).
# The fixture project is intentionally excluded. Exits non-zero if dead code is found.
# Usage: sh scripts/selfscan.sh [extra deadcode args...]
set -eu

deadcode scan --ignore tests/fixtures/ "$@"
