# argparse: the camera origin and the controller host for this run.
import argparse

# asyncio: runs the page server until the process is stopped.
import asyncio

# controller_host / camera_stream_url: reject a URL pasted into the wrong argument.
# serve: bind localhost, open the page, and forward wheel speeds.
from control_surface.server import camera_stream_url, controller_host, serve


# Turn a usage error from the checkers into the message argparse prints.
def _camera_arg(value):
    try:
        return camera_stream_url(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


# Same as _camera_arg, for the controller host.
def _host_arg(value):
    try:
        return controller_host(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


# Parse the two addresses and run until Ctrl-C. The flag value is already the stream URL.
def main(argv=None):
    parser = argparse.ArgumentParser(description="Localhost rover control page")
    parser.add_argument(
        "--camera-url",
        dest="stream_url",
        required=True,
        type=_camera_arg,
        help="Camera origin, for example http://192.168.1.20. The page adds /stream.",
    )
    parser.add_argument(
        "--controller-host",
        required=True,
        type=_host_arg,
        help="Controller IP or hostname. Speeds go to UDP port 9000.",
    )
    args = parser.parse_args(argv)
    try:
        asyncio.run(serve(args.stream_url, args.controller_host))
    except KeyboardInterrupt:
        print("control surface stopped")


if __name__ == "__main__":
    main()
