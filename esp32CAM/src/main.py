# sys: add repo folders when this file is run from the laptop instead of the board.
# socket: listen on port 80 so a desktop browser can fetch the page and JPEGs.
import socket
import sys

# WifiManager: join a saved network or open the setup portal.
# http: read the request and pick the path out of the first line.
try:
    from wifi import WifiManager, http
except ImportError:
    sys.path.insert(0, "../../shared")
    from wifi import WifiManager, http

# Camera: one JPEG at a time from the OV2640.
# pages: the HTML viewer that reloads /capture.
try:
    from cam import Camera, pages
except ImportError:
    sys.path.insert(0, "camera")
    import pages
    from cam_manager import Camera


# Send a small HTML document and close the client.
def _send_html(client, body, status_code=200):
    client.send(f"HTTP/1.1 {status_code} OK\r\n")
    client.send("Content-Type: text/html\r\n")
    client.send("Connection: close\r\n\r\n")
    client.sendall(body)
    client.close()


# Send one JPEG, or a short error if this shot failed.
def _send_jpeg(client, buf):
    if not buf:
        _send_html(client, "capture failed", 500)
        return
    client.send("HTTP/1.1 200 OK\r\n")
    client.send("Content-Type: image/jpeg\r\n")
    client.send("Content-Length: %d\r\n" % len(buf))
    client.send("Cache-Control: no-store\r\n")
    client.send("Connection: close\r\n\r\n")
    client.sendall(buf)
    client.close()


# Read one HTTP request and serve / (HTML) or /capture (one JPEG).
def _handle_client(client, cam):
    client.settimeout(5.0)
    request = http.read_request(client)
    if not request:
        client.close()
        return
    try:
        url = http.path_from_request(request)
    except Exception:
        _send_html(client, "not found", 404)
        return
    if url == "":
        _send_html(client, pages.viewer())
    elif url == "capture":
        _send_jpeg(client, cam.capture())
    else:
        _send_html(client, "not found", 404)


# Accept browser connections one at a time after WiFi and the camera are ready.
def serve(cam, ip):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("", 80))
    server.listen(1)
    print("Camera page at http://%s/" % ip)
    while True:
        client, _addr = server.accept()
        try:
            _handle_client(client, cam)
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            print("client error:", exc)
            try:
                client.close()
            except Exception:
                pass


# Join WiFi first, then start the sensor, then serve the viewer.
wm = WifiManager()
wm.connect()
ip = wm.get_address()[0]

cam = Camera()
cam.init()

serve(cam, ip)
