# asyncio: the UDP send loop shares the server thread and can be cancelled when the tab closes.
import asyncio

# html: put the camera URL into the page without letting it break out of the attribute.
import html

# pathlib: index.html lives next to this module.
import pathlib

# socket: one UDP datagram carries the latest left and right wheel speeds.
import socket

# webbrowser: open the localhost page once the server is actually listening.
import webbrowser

# urlsplit: take the camera origin and reject a path, so /stream is added exactly once.
from urllib.parse import urlsplit

# web: serves the page on localhost and accepts one driving WebSocket.
from aiohttp import web

# speeds_from_text: held keys, buttons, and stick axes become two wheel speeds.
from control_surface.drive import speeds_from_text

# This process is local. The controller is a different machine, reached only by UDP.
# UDP_PORT is the same number esp32Controller/src/main.py binds.
HTTP_HOST = "127.0.0.1"
HTTP_PORT = 8765
UDP_PORT = 9000
UDP_INTERVAL_S = 0.1
STOP_PACKETS = 5

_PAGE_PATH = pathlib.Path(__file__).with_name("index.html")


# Camera origin in, stream URL out. The page's image tag uses only the result.
def camera_stream_url(camera_url):
    parsed = urlsplit(camera_url.strip())
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("camera-url must look like http://192.168.1.20")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError("camera-url is the camera origin, without /stream")
    return f"{scheme}://{parsed.netloc}/stream"


# Host only. The UDP port is fixed, so a pasted URL or ":9000" is a usage error.
def controller_host(host):
    cleaned = host.strip()
    if (
        not cleaned
        or "://" in cleaned
        or "/" in cleaned
        or ":" in cleaned
        or " " in cleaned
    ):
        raise ValueError("controller-host is an IP or hostname, without a port")
    return cleaned


# Stamp the stream URL into the single placeholder. The browser then loads the camera itself.
def render_page(stream_url):
    template = _PAGE_PATH.read_text(encoding="utf-8")
    if template.count("{{stream_url}}") != 1:
        raise RuntimeError("index.html must contain one {{stream_url}}")
    safe = html.escape(stream_url, quote=True)
    return template.replace("{{stream_url}}", safe)


# Outbound speeds. send blocks only for a local UDP write, which is enough at 10 Hz.
class UdpDrive:
    # Open an unbound UDP socket. The controller address is filled in on each send.
    def __init__(self, host, port):
        self._address = (host, port)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # One text datagram: "left right", each in -1..1. Positive is forward.
    def send(self, left, right):
        packet = f"{left:.4f} {right:.4f}".encode("ascii")
        self._sock.sendto(packet, self._address)

    # Repeat stop so a single dropped packet still arrives before the board's own timeout.
    def send_stop_burst(self):
        try:
            for _ in range(STOP_PACKETS):
                self.send(0.0, 0.0)
        except OSError as exc:
            print("controller stop failed:", exc)

    # Drop the socket after the last stop packets have been handed to the OS.
    def close(self):
        self._sock.close()


# The one allowed browser, and the speeds its latest message asked for.
class DriveHub:
    # link is the UDP sender. No task runs until a browser claims the page.
    def __init__(self, link):
        self.link = link
        self.client = None
        self.speeds = (0.0, 0.0)
        self._sender = None

    # False when a tab is already driving. No await in here, so two connects cannot both win.
    def claim(self, ws):
        if self.client is not None:
            return False
        self.client = ws
        self.speeds = (0.0, 0.0)
        self._sender = asyncio.create_task(self._send_latest())
        return True

    # Remember the newest command. The send loop picks it up on its next tick.
    def set_speeds(self, speeds):
        self.speeds = speeds

    # Stop the 10 Hz loop, then send a short run of zeros. Further sends stay quiet.
    async def release(self):
        self.client = None
        self.speeds = (0.0, 0.0)
        sender = self._sender
        self._sender = None
        if sender is not None:
            sender.cancel()
            try:
                await sender
            except asyncio.CancelledError:
                pass
            except OSError as exc:
                print("controller send failed:", exc)
        self.link.send_stop_burst()

    # Heartbeat, including zeros, so "held at stop" is a command and silence means the link died.
    async def _send_latest(self):
        try:
            while True:
                left, right = self.speeds
                self.link.send(left, right)
                await asyncio.sleep(UDP_INTERVAL_S)
        except OSError as exc:
            print("controller send failed:", exc)


# Keys for data stored on the app. Plain strings warn on current aiohttp.
PAGE_KEY = web.AppKey("page", str)
HUB_KEY = web.AppKey("hub", DriveHub)


# The page, with the camera URL already filled in.
async def index(request):
    return web.Response(
        text=request.app[PAGE_KEY], content_type="text/html", charset="utf-8"
    )


# One WebSocket. A second tab is told to stop and closed; it does not replace the first.
async def drive_socket(request):
    hub = request.app[HUB_KEY]
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    if not hub.claim(ws):
        await ws.send_json({"type": "error", "message": "already driving"})
        await ws.close()
        return ws
    try:
        async for msg in ws:
            if msg.type != web.WSMsgType.TEXT:
                continue
            speeds = speeds_from_text(msg.data)
            if speeds is not None:
                hub.set_speeds(speeds)
    finally:
        if hub.client is ws:
            await hub.release()
    return ws


# Routes for the page and the driving socket. Nothing here listens beyond localhost.
def create_app(page_html, hub):
    app = web.Application()
    app[PAGE_KEY] = page_html
    app[HUB_KEY] = hub
    app.router.add_get("/", index)
    app.router.add_get("/drive", drive_socket)
    return app


# Best-effort. The URL is already printed, so a missing desktop does not hide where to go.
def _open_browser(local_url):
    try:
        opened = webbrowser.open(local_url)
    except webbrowser.Error as exc:
        print("could not open a browser:", exc)
        print("open this URL:", local_url)
        return
    if not opened:
        print("open this URL:", local_url)


# Bind localhost, open the page, and send speeds until the process is stopped.
async def serve(stream_url, host):
    page = render_page(stream_url)
    link = UdpDrive(host, UDP_PORT)
    hub = DriveHub(link)
    app = create_app(page, hub)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, HTTP_HOST, HTTP_PORT)
    try:
        await site.start()
        local_url = f"http://{HTTP_HOST}:{HTTP_PORT}"
        print("control surface", local_url)
        print("camera stream", stream_url)
        print("controller", host, "udp", UDP_PORT)
        _open_browser(local_url)
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        link.send_stop_burst()
        link.close()
