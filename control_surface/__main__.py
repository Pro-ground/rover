# argparse: optional address flags. When omitted, the values come from the environment.
import argparse

# asyncio: runs the page server until the process is stopped.
import asyncio

# os: the process environment. A value already exported in the shell beats the .env file.
import os

# Path: .env is read from the repository root, beside this package.
from pathlib import Path

# controller_host / camera_stream_url: reject a URL pasted into the wrong field.
# serve: bind localhost, open the page, and forward wheel speeds.
from control_surface.server import camera_stream_url, controller_host, serve

# Names read from the shell or from .env. Flags with the same meaning override both.
CAMERA_ENV = "ROVER_CAMERA_URL"
HOST_ENV = "ROVER_CONTROLLER_HOST"

# Repository root: this file is control_surface/__main__.py, one directory down.
ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


# Copy NAME=value lines into environ. Leave keys that are already set, so a shell export wins.
def load_env_file(path, environ):
    if not path.is_file():
        return
    for line_number, raw in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line.removeprefix("export ").strip()
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key:
            raise ValueError(f"{path}:{line_number}: expected NAME=value")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key not in environ:
            environ[key] = value


# Flag, then environment. Either source is checked as a camera origin or a bare host.
def resolve_targets(camera_arg, host_arg, environ):
    camera = camera_arg or environ.get(CAMERA_ENV)
    host = host_arg or environ.get(HOST_ENV)
    if not camera:
        raise ValueError("set --camera-url or ROVER_CAMERA_URL in .env")
    if not host:
        raise ValueError("set --controller-host or ROVER_CONTROLLER_HOST in .env")
    return camera_stream_url(camera), controller_host(host)


# The two optional overrides. Help text is what --help prints.
def _parser():
    parser = argparse.ArgumentParser(description="Localhost rover control page")
    parser.add_argument(
        "--camera-url",
        help="Camera origin, for example http://192.168.1.20. Overrides ROVER_CAMERA_URL.",
    )
    parser.add_argument(
        "--controller-host",
        help="Controller IP or hostname. Overrides ROVER_CONTROLLER_HOST.",
    )
    return parser


# Load .env, pick the two addresses, and run until Ctrl-C.
def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        load_env_file(ENV_PATH, os.environ)
        stream_url, host = resolve_targets(
            args.camera_url, args.controller_host, os.environ
        )
    except ValueError as exc:
        parser.error(str(exc))
    try:
        asyncio.run(serve(stream_url, host))
    except KeyboardInterrupt:
        print("control surface stopped")


if __name__ == "__main__":
    main()
