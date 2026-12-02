# machine: reboot the board after WiFi is configured, if policy asked for a reset.
# socket: TCP server on port 80 for the setup website.
import socket

# time: pause before reboot, and a short wait after a configure response.
import time

import machine

# credentials: save a working SSID/password after the form succeeds.
# http: read/parse/send HTTP without this file knowing percent-encoding details.
# pages: HTML fragments for the form and status messages.
# status_led: resume blinking if a form join failed and turned the LED off.
from . import credentials, http, pages, status_led


# Open a WPA2 hotspot and serve the setup website until a station connection succeeds.
def serve(radio, ap_ssid, ap_password, reboot=True, debug=False):
    radio.start_ap(ap_ssid, ap_password)
    # Recreate the listening socket so a previous bind on port 80 does not fail.
    server_socket = socket.socket()
    server_socket.close()
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(("", 80))
    server_socket.listen(1)
    print(
        "Connect to",
        ap_ssid,
        "with the password",
        ap_password,
        "and access the captive portal at",
        radio.ap_ip(),
    )
    # One client at a time: accept HTTP, route it, then close. Exit the loop by returning on error.
    while True:
        if radio.is_connected():
            radio.stop_ap()
            if reboot:
                print("The device will reboot in 5 seconds.")
                time.sleep(5)
                machine.reset()
        else:
            status_led.blink()
        client, addr = server_socket.accept()
        try:
            _handle_client(client, radio, debug)
        except Exception as error:
            if debug:
                print(error)
            return
        finally:
            client.close()


# Read one HTTP request and dispatch / , /configure, or 404.
def _handle_client(client, radio, debug):
    client.settimeout(5.0)
    request = http.read_request(client, debug)
    if not request:
        return
    if debug:
        print(http.url_decode(request, debug))
    url = http.path_from_request(request)
    if url == "":
        _handle_root(client, radio)
    elif url == "configure":
        _handle_configure(client, request, radio, debug)
    else:
        http.send_response(client, pages.not_found(), 404)


# Home page: list scanned SSIDs as radio buttons plus a password field, POSTed to /configure.
def _handle_root(client, radio):
    http.send_header(client)
    client.sendall(pages.form_head())
    for ssid in radio.scan_ssids():
        client.sendall(pages.ssid_radio(ssid))
    client.sendall(pages.form_tail())
    client.close()


# Handle the form POST: decode ssid/password, try to join, and save /wifi.dat on success.
def _handle_configure(client, request, radio, debug):
    parsed = http.form_credentials(request, debug)
    if parsed:
        ssid, password = parsed
        if len(ssid) == 0:
            http.send_response(client, pages.ssid_required(), 400)
        elif radio.try_join(ssid, password):
            http.send_response(client, pages.connect_success(ssid, radio.station_ip()))
            profiles = credentials.read_credentials(debug)
            profiles[ssid] = password
            credentials.write_credentials(profiles)
            time.sleep(5)
        else:
            http.send_response(client, pages.connect_failure(ssid))
            time.sleep(5)
    else:
        http.send_response(client, pages.params_missing(), 400)
        time.sleep(5)
