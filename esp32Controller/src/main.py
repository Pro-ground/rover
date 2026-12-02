# errno: names for "no datagram yet", so a real socket failure still stops the motors.
import errno

# socket: receives wheel speeds from the laptop. One datagram is one command.
import socket

# time: measures silence. The clock wraps; ticks_diff handles that.
import time

# machine: PWM outputs for the two DRV8833 boards (four motors).
import machine

# wifi: joins a saved network, or the setup portal if none is saved.
# That package also owns GPIO 2 (the onboard LED). This file does not drive it.
import wifi

# How long the motors may keep the last command after packets stop arriving.
STALE_MS = 250

# Must match the port the laptop control surface sends to.
UDP_PORT = 9000

# Above the audible range, so the H-bridges do not whine while a speed is held.
PWM_HZ = 20000

# Full-scale duty for machine.PWM.duty_u16. Zero is the electrical off used by stop.
DUTY_FULL = 65535


# Each tuple is (forward pin, reverse pin): the first pin drives the wheel forward.
# The front connectors are crossed on the chassis. A one-pin test showed 12/13 is
# the right-front wheel and 14/27 is the left-front wheel.
RIGHT_FRONT = (12, 13)
LEFT_REAR = (25, 26)
LEFT_FRONT = (14, 27)
RIGHT_REAR = (32, 33)

# Filled in by setup_motors. Empty until then, so stop is safe during early failure.
_left = []
_right = []


# Clip a wheel speed into -1..1. Reject NaN and infinities so a bad packet cannot drive.
def clamp_speed(value):
    if value != value or value == float("inf") or value == float("-inf"):
        return None
    if value > 1:
        return 1.0
    if value < -1:
        return -1.0
    return value


# Map a speed onto one motor: PWM on the active direction pin, the other pin held off.
def set_motor(forward, reverse, speed):
    duty = int(abs(speed) * DUTY_FULL)
    if speed > 0:
        forward.duty_u16(duty)
        reverse.duty_u16(0)
    elif speed < 0:
        forward.duty_u16(0)
        reverse.duty_u16(duty)
    else:
        forward.duty_u16(0)
        reverse.duty_u16(0)


# Apply one speed to each side. Both motors on a side always match (skid steer).
def set_sides(left, right):
    for forward, reverse in _left:
        set_motor(forward, reverse, left)
    for forward, reverse in _right:
        set_motor(forward, reverse, right)


# Both sides full forward. Thin wrapper so the REPL can still nudge the rover.
def motor_forward():
    set_sides(1, 1)


# Both sides full reverse.
def motor_backward():
    set_sides(-1, -1)


# All eight direction pins off. Same coast-stop as the old all-low outputs.
def motor_stop():
    set_sides(0, 0)


# Start every direction pin at duty 0 before Wi-Fi, which can block for a long time.
def setup_motors():
    _left.clear()
    _right.clear()
    for pins in (LEFT_FRONT, LEFT_REAR):
        _left.append(_pwm_pair(pins))
    for pins in (RIGHT_FRONT, RIGHT_REAR):
        _right.append(_pwm_pair(pins))
    motor_stop()


# One H-bridge channel: two PWM objects, already at the shared frequency and off.
def _pwm_pair(pins):
    forward = machine.PWM(machine.Pin(pins[0]), freq=PWM_HZ, duty_u16=0)
    reverse = machine.PWM(machine.Pin(pins[1]), freq=PWM_HZ, duty_u16=0)
    return forward, reverse


# Two floats, "left right". None means ignore this datagram and do not refresh the timer.
def parse_speeds(packet):
    try:
        text = packet.decode("utf-8").strip()
    except UnicodeError:
        return None
    parts = text.split()
    if len(parts) != 2:
        return None
    try:
        left = clamp_speed(float(parts[0]))
        right = clamp_speed(float(parts[1]))
    except ValueError:
        return None
    if left is None or right is None:
        return None
    return left, right


# Next datagram, or None when the short wait expires with nothing to read.
def read_packet(sock):
    try:
        packet, _addr = sock.recvfrom(64)
    except OSError as exc:
        err = exc.args[0] if exc.args else None
        # EWOULDBLOCK is the same idea as EAGAIN, and some builds only define one of them.
        quiet = (
            errno.ETIMEDOUT,
            errno.EAGAIN,
            getattr(errno, "EWOULDBLOCK", errno.EAGAIN),
        )
        if err in quiet:
            return None
        raise
    return packet


# Apply fresh speeds. If packets stop, drop the outputs instead of keeping the last drive.
def serve_commands(sock):
    last_rx_ms = None
    while True:
        packet = read_packet(sock)
        now_ms = time.ticks_ms()
        if packet is not None:
            speeds = parse_speeds(packet)
            if speeds is not None:
                set_sides(speeds[0], speeds[1])
                last_rx_ms = now_ms
        if last_rx_ms is not None and time.ticks_diff(now_ms, last_rx_ms) > STALE_MS:
            motor_stop()
            last_rx_ms = None


# Motors off, join Wi-Fi, then listen. Returns if there is no address to print.
def main():
    setup_motors()
    manager = wifi.WifiManager()
    manager.connect()
    if not manager.is_connected():
        print("controller has no network address")
        return
    print("controller address", manager.get_address()[0])
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind(("0.0.0.0", UDP_PORT))
        # Wake often enough to notice a quarter-second of silence between packets.
        sock.settimeout(0.05)
        print("controller listening on udp", UDP_PORT)
        serve_commands(sock)
    finally:
        sock.close()


# Boot runs this file. Any failure still leaves the H-bridges off.
try:
    main()
except Exception as exc:
    print("error:", exc)
    raise
finally:
    motor_stop()
