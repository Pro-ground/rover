# unittest: checks the drive law without a board, a browser, or a network.
import unittest

# drive: pure mapping from held inputs to left and right wheel speeds.
from control_surface.drive import (
    STICK_DEADZONE,
    apply_deadzone,
    command_from_payload,
    drive_command,
    mix,
    speeds_from_text,
)


# Skid-steer mix and the stick deadzone, independent of which input produced them.
class MixTests(unittest.TestCase):
    # Full forward is both sides equal. A pure turn spins the sides in opposite directions.
    def test_straight_and_pivot(self):
        self.assertEqual(mix(1, 0), (1, 1))
        self.assertEqual(mix(0, 1), (1, -1))
        self.assertEqual(mix(0, -1), (-1, 1))

    # Throttle and steer both at full scale must not ask a wheel for more than 1.
    def test_forward_right_arc_is_clamped(self):
        self.assertEqual(mix(1, 1), (1, 0))

    # Values inside the deadzone are zero. The outer end of the stick is still full scale.
    def test_deadzone_cuts_noise_and_keeps_full_scale(self):
        self.assertEqual(STICK_DEADZONE, 0.15)
        self.assertEqual(apply_deadzone(0.15), 0.0)
        self.assertEqual(apply_deadzone(-0.1), 0.0)
        self.assertAlmostEqual(apply_deadzone(0.575), 0.5)
        self.assertAlmostEqual(apply_deadzone(-0.575), -0.5)
        self.assertEqual(apply_deadzone(1), 1.0)
        self.assertEqual(apply_deadzone(-1), -1.0)
        self.assertEqual(apply_deadzone(1.2), 1.0)


# Keyboard, on-screen buttons, d-pad, and stick. Digital input replaces the stick.
class InputTests(unittest.TestCase):
    # WASD and the arrow keys are the same four full-scale directions.
    def test_keys_and_arrows(self):
        self.assertEqual(drive_command(["KeyW"], [], None, ()), (1, 1))
        self.assertEqual(drive_command(["ArrowUp"], [], None, ()), (1, 1))
        self.assertEqual(drive_command(["KeyS"], [], None, ()), (-1, -1))
        self.assertEqual(drive_command(["KeyA"], [], None, ()), (-1, 1))
        self.assertEqual(drive_command(["KeyD"], [], None, ()), (1, -1))

    # Forward against back is stop. Forward with a left turn drives only the right side.
    def test_opposites_cancel_and_forward_left_is_an_arc(self):
        self.assertEqual(drive_command(["KeyW", "KeyS"], [], None, ()), (0, 0))
        self.assertEqual(drive_command(["KeyW", "KeyA"], [], None, ()), (0, 1))

    # Stick up is forward. Gamepad Y is negative in that direction, and the mapping flips it.
    def test_stick_forward_and_right(self):
        self.assertEqual(drive_command([], [], (0, -1), ()), (1, 1))
        self.assertEqual(drive_command([], [], (1, 0), ()), (1, -1))

    # A stick that is only slightly off center must not creep the rover.
    def test_stick_noise_is_stop(self):
        self.assertEqual(drive_command([], [], (0.1, -0.1), ()), (0, 0))

    # An on-screen button or a d-pad direction replaces whatever the stick is doing.
    def test_buttons_override_the_stick(self):
        stick_back = (0, 1)
        self.assertEqual(drive_command([], ["forward"], stick_back, ()), (1, 1))
        buttons = [False] * 15
        buttons[14] = True
        self.assertEqual(drive_command([], [], (1, 0), buttons), (-1, 1))

    # Space and Xbox B are stop even when a direction and the stick are also held.
    def test_space_and_b_force_stop(self):
        self.assertEqual(drive_command(["Space", "KeyW"], [], (0, -1), ()), (0, 0))
        buttons = [False, True]
        self.assertEqual(drive_command([], [], (0, -1), buttons), (0, 0))

    # Field names here are the JSON the page sends. A non-object is ignored.
    def test_payload_uses_the_page_field_names(self):
        payload = {
            "keys": ["KeyW"],
            "pointer": [],
            "axes": [1, 0],
            "padButtons": [],
        }
        self.assertEqual(command_from_payload(payload), (1, 1))
        self.assertIsNone(command_from_payload(["nope"]))
        self.assertEqual(command_from_payload({}), (0, 0))

    # Broken text keeps the previous command. An empty object is an actual stop.
    def test_text_frames(self):
        self.assertIsNone(speeds_from_text("not json"))
        self.assertEqual(speeds_from_text("{}"), (0, 0))
