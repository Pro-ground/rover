# json: the page sends one object of keys, on-screen buttons, stick axes, and pad buttons.
import json

# Stick deflection inside this radius is treated as hands-off. Xbox sticks rest a little off center.
STICK_DEADZONE = 0.15

# KeyboardEvent.code values. Arrows and WASD are the same commands.
FORWARD_KEYS = frozenset({"KeyW", "ArrowUp"})
BACK_KEYS = frozenset({"KeyS", "ArrowDown"})
LEFT_KEYS = frozenset({"KeyA", "ArrowLeft"})
RIGHT_KEYS = frozenset({"KeyD", "ArrowRight"})
STOP_KEYS = frozenset({"Space"})

# Standard gamepad mapping: B is the right face button, then the d-pad.
BUTTON_B = 1
DPAD_UP = 12
DPAD_DOWN = 13
DPAD_LEFT = 14
DPAD_RIGHT = 15


# Ignore stick noise, then stretch the rest of the travel so the edge is still full scale.
def apply_deadzone(value, threshold=STICK_DEADZONE):
    if value != value or value == float("inf") or value == float("-inf"):
        return 0.0
    magnitude = abs(value)
    if magnitude <= threshold:
        return 0.0
    scaled = (magnitude - threshold) / (1.0 - threshold)
    if scaled > 1.0:
        scaled = 1.0
    if value < 0.0:
        return -scaled
    return scaled


# Keep a mixed wheel speed inside the range the controller will accept.
def clamp(value):
    if value > 1.0:
        return 1.0
    if value < -1.0:
        return -1.0
    return value


# Left and right speeds for skid steer. Positive steer turns right (left side faster).
def mix(throttle, steer):
    return clamp(throttle + steer), clamp(throttle - steer)


# True when that pad button index is present and pressed. Missing indexes are released.
def _down(buttons, index):
    return index < len(buttons) and buttons[index] is True


# Held keys, on-screen buttons, and d-pad into one full-scale throttle and steer.
# Forward and back cancel. Left and right cancel. A turn combined with throttle is an arc.
def _digital_command(keys, pointer, buttons):
    forward = (
        bool(keys & FORWARD_KEYS) or "forward" in pointer or _down(buttons, DPAD_UP)
    )
    back = bool(keys & BACK_KEYS) or "back" in pointer or _down(buttons, DPAD_DOWN)
    left = bool(keys & LEFT_KEYS) or "left" in pointer or _down(buttons, DPAD_LEFT)
    right = bool(keys & RIGHT_KEYS) or "right" in pointer or _down(buttons, DPAD_RIGHT)
    if not (forward or back or left or right):
        return None
    throttle = (1.0 if forward else 0.0) - (1.0 if back else 0.0)
    steer = (1.0 if right else 0.0) - (1.0 if left else 0.0)
    return mix(throttle, steer)


# Wheel speeds for one snapshot. Space or B forces stop. Digital input wins over the stick.
def drive_command(keys, pointer, axes, pad_buttons):
    held_keys = set(keys)
    held_pointer = set(pointer)
    buttons = tuple(pad_buttons)
    if held_keys & STOP_KEYS or _down(buttons, BUTTON_B):
        return (0.0, 0.0)
    digital = _digital_command(held_keys, held_pointer, buttons)
    if digital is not None:
        return digital
    if axes is None:
        return (0.0, 0.0)
    # Gamepad Y is negative when the stick is pushed away, which is forward.
    steer = apply_deadzone(float(axes[0]))
    throttle = apply_deadzone(-float(axes[1]))
    return mix(throttle, steer)


# Keep only strings, so a malformed list cannot throw while a rover is moving.
def _string_set(value):
    if not isinstance(value, list):
        return set()
    return {item for item in value if isinstance(item, str)}


# First two stick axes, or None when the browser has no pad (or sent something else).
def _axes(value):
    if not isinstance(value, list) or len(value) < 2:
        return None
    try:
        return (float(value[0]), float(value[1]))
    except (TypeError, ValueError):
        return None


# JSON true becomes a press. Anything else in the list is treated as released.
def _button_flags(value):
    if not isinstance(value, list):
        return ()
    return tuple(item is True for item in value)


# Map one browser message onto wheel speeds. None means "not a message", so the last command stands.
def command_from_payload(payload):
    if not isinstance(payload, dict):
        return None
    return drive_command(
        _string_set(payload.get("keys")),
        _string_set(payload.get("pointer")),
        _axes(payload.get("axes")),
        _button_flags(payload.get("padButtons")),
    )


# Decode a WebSocket text frame. Bad JSON is ignored; an empty object is a real stop.
def speeds_from_text(text):
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None
    return command_from_payload(payload)
