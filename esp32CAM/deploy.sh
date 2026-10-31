#!/usr/bin/env bash
# Copy this board's firmware over USB. Does not touch wifi.dat on the device.
set -euo pipefail

# PORT: this board's serial device or mpremote id. Never default ttyUSB0 — both boards may be plugged in.
if [[ -z "${PORT:-}" ]]; then
    echo "Set PORT to this board serial device, e.g. PORT=/dev/ttyUSB0 $0" >&2
    exit 1
fi

# Paths from this script's location so it works no matter what the current directory is.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MPREMOTE="$ROOT/.venv/bin/mpremote"

# Fail early if the venv tool is missing instead of picking up a random system mpremote.
if [[ ! -x "$MPREMOTE" ]]; then
    echo "mpremote not found at $MPREMOTE — install it in the project venv." >&2
    exit 1
fi

# Talk to this board only. mpremote needs -r before cp/rm, not after.
mp() {
    "$MPREMOTE" connect "$PORT" "$@"
}

# Replace the CAM app tree only. Package name is cam so it does not hide firmware import camera.
# Copy wifi into :lib (which exists). mpremote will not create :lib/wifi from a flat folder.
mp fs mkdir :lib || true
mp fs -r rm :lib/wifi || true
mp fs -r cp "$ROOT/shared/wifi" :lib
mp fs -r rm :lib/cam || true
mp fs -r rm :camera || true
mp fs mkdir :lib/cam || true
mp fs cp "$SCRIPT_DIR/src/camera/__init__.py" :lib/cam/__init__.py
mp fs cp "$SCRIPT_DIR/src/camera/cam_manager.py" :lib/cam/cam_manager.py
mp fs cp "$SCRIPT_DIR/src/camera/pages.py" :lib/cam/pages.py
mp fs cp "$SCRIPT_DIR/src/main.py" :main.py

echo "Deployed CAM firmware to $PORT"
