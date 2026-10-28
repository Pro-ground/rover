#!/usr/bin/env bash
# Copy this board's firmware over USB. Does not touch wifi.dat on the device.
set -euo pipefail

# PORT: this board's serial device or mpremote id. Never default ttyUSB0 — both boards may be plugged in.
: "${PORT:?Set PORT to this board's serial device, e.g. PORT=/dev/ttyUSB0 $0}"

# Paths from this script's location so it works no matter what the current directory is.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MPREMOTE="$ROOT/.venv/bin/mpremote"

# Fail early if the venv tool is missing instead of picking up a random system mpremote.
if [[ ! -x "$MPREMOTE" ]]; then
    echo "mpremote not found at $MPREMOTE — install it in the project venv." >&2
    exit 1
fi

# Replace the controller app tree only: shared wifi package plus this board's main.py.
"$MPREMOTE" connect "$PORT" mkdir :lib || true
"$MPREMOTE" connect "$PORT" rm -r :lib/wifi || true
"$MPREMOTE" connect "$PORT" cp -r "$ROOT/shared/wifi" :lib/wifi
"$MPREMOTE" connect "$PORT" cp "$SCRIPT_DIR/code/main.py" :main.py

echo "Deployed controller firmware to $PORT"
