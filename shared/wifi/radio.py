# time: delay between polls while waiting for the station radio to get an IP.
import time

# network: MicroPython WiFi driver; STA_IF is "join a router", AP_IF is "become a hotspot".
import network

# status_led: blue GPIO 2 LED — solid when joined, blink in setup, off otherwise.
from . import status_led

# WPA2-PSK; the numeric mode the access-point interface expects.
AUTH_WPA2_PSK = 3


# Owns the two WiFi interfaces for the life of the firmware. This is stateful on purpose:
# the STA and AP objects must stay the same ones we activated at boot.
class Radio:
    # Open the station radio immediately so we can scan and join. AP stays off until setup needs a hotspot.
    def __init__(self):
        # Station interface: the radio used to connect TO an existing router.
        self.wlan_sta = network.WLAN(network.STA_IF)
        self.wlan_sta.active(True)
        # Access-point interface: the radio used to BE a hotspot during setup.
        self.wlan_ap = network.WLAN(network.AP_IF)
        # Prevents the device from automatically trying to connect to the last saved network without first going through the steps defined in the code.
        self.wlan_sta.disconnect()
        status_led.off()

    # Nearby network names as UTF-8 strings. Used to match saved passwords and to fill the portal form.
    def scan_ssids(self):
        names = []
        for ssid, *_ in self.wlan_sta.scan():
            names.append(ssid.decode("utf-8"))
        return names

    # Ask the station radio to join one network and wait up to ~10 seconds for an IP.
    def try_join(self, ssid, password):
        print("Trying to connect to:", ssid)
        self.wlan_sta.connect(ssid, password)
        for _ in range(100):
            if self.wlan_sta.isconnected():
                print("\nConnected! Network information:", self.wlan_sta.ifconfig())
                status_led.on()
                return True
            print(".", end="")
            time.sleep_ms(100)
        print("\nConnection failed!")
        self.wlan_sta.disconnect()
        return False

    # Drop the station connection if one is active. Does not stop the setup hotspot.
    def disconnect(self):
        if self.wlan_sta.isconnected():
            self.wlan_sta.disconnect()
        status_led.off()

    # True when the station interface has an IP from a router.
    def is_connected(self):
        return self.wlan_sta.isconnected()

    # Return (IP, subnet, gateway, DNS) for the station interface.
    def ifconfig(self):
        return self.wlan_sta.ifconfig()

    # Station IP address only; used in the "connected" HTML page.
    def station_ip(self):
        return self.wlan_sta.ifconfig()[0]

    # Become a WPA2 hotspot so a phone can load the setup site.
    def start_ap(self, ssid, password, authmode=AUTH_WPA2_PSK):
        self.wlan_ap.active(True)
        self.wlan_ap.config(essid=ssid, password=password, authmode=authmode)
        status_led.blink()

    # Turn the setup hotspot off after the station has joined a real network.
    def stop_ap(self):
        self.wlan_ap.active(False)

    # Access-point IP so the serial log can tell the user where to point a browser.
    def ap_ip(self):
        return self.wlan_ap.ifconfig()[0]
