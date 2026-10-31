# credentials: saved router passwords, so connect() can try networks already in range.
# portal: setup website used when no saved network works.
# status_led: light GPIO 2 if we skip join because the station is already up.
from . import credentials, portal, status_led


# Try saved networks that are currently visible; if none work, start the setup portal.
def connect(radio, ap_ssid, ap_password, reboot=True, debug=False):
    if radio.is_connected():
        status_led.on()
        return
    profiles = credentials.read_credentials(debug)
    for ssid in radio.scan_ssids():
        if ssid in profiles:
            if radio.try_join(ssid, profiles[ssid]):
                return
    print("Could not connect to any WiFi network. Starting the configuration portal...")
    portal.serve(radio, ap_ssid, ap_password, reboot=reboot, debug=debug)
