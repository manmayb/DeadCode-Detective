#!/usr/bin/env sh
# Create a virtual environment and install DeadCode Detective with dev dependencies.
# Usage: sh scripts/dev-setup.sh
set -eu

PYTHON="${PYTHON:-python3}"
VENV_DIR="${VENV_DIR:-.venv}"

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment in $VENV_DIR ..."
  "$PYTHON" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
. "$VENV_DIR/bin/activate"

echo "Installing package with dev extras ..."
pip install -e ".[dev]"

echo
echo "Done. Activate with: . $VENV_DIR/bin/activate"
echo "Then run: pytest -q"
