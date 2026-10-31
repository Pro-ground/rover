# machine: GPIO 2 is the blue user LED; Timer blinks it while the setup portal blocks on accept().
from machine import Pin, Timer

# Freenove CAM IO2 and the CH340 controller's onboard LED. Active-low: 0 is on, 1 is off.
_PIN = 2

# Claim the pin once, starting off so boot is not left with a lit LED.
_pin = Pin(_PIN, Pin.OUT, value=1)

# Hardware timer 0; created lazily so importing this module does not start blinking.
_timer = None

# True while a periodic callback is toggling the pin.
_blinking = False


# Stop the timer if a blink is running. Safe to call when already idle.
def _stop_blink():
    global _blinking, _timer
    if _timer is not None:
        _timer.deinit()
    _blinking = False


# Timer callback: invert the pin. Keep this allocation-free.
def _toggle(_t):
    _pin.value(1 - _pin.value())


# Solid on: station has joined a router.
def on():
    _stop_blink()
    _pin.value(0)


# Off: no station IP, and not advertising the setup hotspot.
def off():
    _stop_blink()
    _pin.value(1)


# Blink until on() or off(). Used while the setup portal is waiting.
def blink(period_ms=400):
    global _blinking, _timer
    if _blinking:
        return
    if _timer is None:
        _timer = Timer(0)
    _blinking = True
    _timer.init(period=period_ms, mode=Timer.PERIODIC, callback=_toggle)
