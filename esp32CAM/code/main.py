# sys: add the repo shared/ folder when this file is run from esp32CAM/code on a PC.
import sys

# utime: pause between "still connected?" checks in the example loop.
import utime

# On the board, copy shared/wifi onto the device as /wifi so this import works.
# In the git repo, shared/ sits two directories above this file.
try:
    from wifi import WifiManager
except ImportError:
    sys.path.insert(0, "../../shared")
    from wifi import WifiManager

# Example of usage: join a saved network or open the setup portal, then poll.

wm = WifiManager()
wm.connect()

while True:
    if wm.is_connected():
        print("Connected!")
    else:
        print("Disconnected!")
    utime.sleep(10)
