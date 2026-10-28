# setup: join-or-portal policy; this class only stores options and a Radio.
from . import setup

# Radio: the two WiFi interfaces this object keeps for its lifetime.
from .radio import Radio


# Thin facade so existing firmware can still construct one object and call connect().
# Length checks apply to the device's own setup hotspot, not the home router.
class WifiManager:
    # Store hotspot name/password and open the station radio.
    def __init__(
        self, ssid="WifiManager", password="wifimanager", reboot=True, debug=False
    ):
        # Avoids simple mistakes with wifi ssid and password lengths, but doesn't check
        # for forbidden or unsupported characters.
        if len(ssid) > 32:
            raise Exception("The SSID cannot be longer than 32 characters.")
        if len(password) < 8:
            raise Exception("The password cannot be less than 8 characters long.")
        self.ap_ssid = ssid
        self.ap_password = password
        # Change to True if you want the device to reboot after configuration.
        # Useful if you're having problems with server applications after configuration.
        self.reboot = reboot
        self.debug = debug
        self.radio = Radio()

    # Try saved networks, then the portal. Blocks until joined or the portal loop exits.
    def connect(self):
        setup.connect(
            self.radio,
            self.ap_ssid,
            self.ap_password,
            reboot=self.reboot,
            debug=self.debug,
        )

    # Drop the station connection if one is active.
    def disconnect(self):
        self.radio.disconnect()

    # True when the station interface has an IP from a router.
    def is_connected(self):
        return self.radio.is_connected()

    # Return (IP, subnet, gateway, DNS) for the station interface.
    def get_address(self):
        return self.radio.ifconfig()
