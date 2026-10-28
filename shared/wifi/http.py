# re: pull the URL path and form fields out of raw HTTP bytes.
import re

# pages: HTML wrappers so this module sends markup without storing page copy.
from . import pages


# Turn percent-encoding (%20, etc.) in the HTTP request back into raw bytes.
# Source: https://forum.micropython.org/viewtopic.php?t=3076
def url_decode(url_string, debug=False):
    if not url_string:
        return b""

    if isinstance(url_string, str):
        url_string = url_string.encode("utf-8")

    bits = url_string.split(b"%")

    if len(bits) == 1:
        return url_string

    res = [bits[0]]
    appnd = res.append
    hextobyte_cache = {}

    for item in bits[1:]:
        try:
            code = item[:2]
            char = hextobyte_cache.get(code)
            if char is None:
                char = hextobyte_cache[code] = bytes([int(code, 16)])
            appnd(char)
            appnd(item[2:])
        except Exception as error:
            if debug:
                print(error)
            appnd(b"%")
            appnd(item)

    return b"".join(res)


# Read until the blank line that ends HTTP headers; extra recv helps Safari send the rest.
def read_request(client, debug=False):
    request = b""
    try:
        while True:
            if "\r\n\r\n" in request:
                # Fix for Safari browser
                request += client.recv(512)
                break
            request += client.recv(128)
    except Exception as error:
        # It's normal to receive timeout errors in this stage, we can safely ignore them.
        if debug:
            print(error)
    return request


# First line of HTTP looks like "GET /path HTTP/1.1"; capture path without the query string.
def path_from_request(request):
    return (
        re.search("(?:GET|POST) /(.*?)(?:\\?.*?)? HTTP", request)
        .group(1)
        .decode("utf-8")
        .rstrip("/")
    )


# Pull ssid and password out of a decoded application/x-www-form-urlencoded POST body.
def form_credentials(request, debug=False):
    match = re.search("ssid=([^&]*)&password=(.*)", url_decode(request, debug))
    if not match:
        return None
    ssid = match.group(1).decode("utf-8")
    password = match.group(2).decode("utf-8")
    return ssid, password


# Write the HTTP status line and headers. Body is sent separately.
def send_header(client, status_code=200):
    client.send(f"""HTTP/1.1 {status_code} OK\r\n""")
    client.send("""Content-Type: text/html\r\n""")
    client.send("""Connection: close\r\n""")


# Wrap HTML in a full page, send it, and close the client socket.
def send_response(client, payload, status_code=200):
    send_header(client, status_code)
    client.sendall(pages.document(payload))
    client.close()
