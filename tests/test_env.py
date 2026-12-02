# tempfile: a throwaway .env, so the test does not touch a real address file.
import tempfile

# unittest: checks address selection without starting the page or opening a socket.
import unittest

# Path: load_env_file takes the file path the startup command would use.
from pathlib import Path

# load_env_file / resolve_targets: .env fills the environment, and flags win over it.
from control_surface.__main__ import load_env_file, resolve_targets


# The file is a stand-in for typing the two addresses on every start.
class EnvFileTests(unittest.TestCase):
    # Comments and blanks are skipped. export and quotes are accepted and then discarded.
    def test_assignments_are_read(self):
        environ = {}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(
                "\n".join(
                    [
                        "# this network",
                        "",
                        "ROVER_CAMERA_URL=http://10.1.2.3",
                        'export ROVER_CONTROLLER_HOST="10.4.5.6"',
                    ]
                ),
                encoding="utf-8",
            )
            load_env_file(path, environ)
        self.assertEqual(
            environ,
            {
                "ROVER_CAMERA_URL": "http://10.1.2.3",
                "ROVER_CONTROLLER_HOST": "10.4.5.6",
            },
        )

    # A value already in the process is the shell export, and the file must not replace it.
    def test_existing_name_is_kept(self):
        environ = {"ROVER_CAMERA_URL": "http://10.9.9.9"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("ROVER_CAMERA_URL=http://10.1.2.3\n", encoding="utf-8")
            load_env_file(path, environ)
        self.assertEqual(environ["ROVER_CAMERA_URL"], "http://10.9.9.9")

    # A missing file is a normal first run. The flags can still supply the addresses.
    def test_missing_file_changes_nothing(self):
        environ = {}
        with tempfile.TemporaryDirectory() as directory:
            load_env_file(Path(directory) / "missing.env", environ)
        self.assertEqual(environ, {})

    # A line that is not an assignment should name itself, not start the rover with half a config.
    def test_bad_line_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("ROVER_CAMERA_URL\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_env_file(path, {})


# Command flags, then the environment. The chosen strings still have to be a real origin and host.
class ResolveTests(unittest.TestCase):
    # The flag replaces the saved camera and controller for this one run.
    def test_flags_beat_the_environment(self):
        stream, host = resolve_targets(
            "http://10.1.2.3",
            "10.4.5.6",
            {
                "ROVER_CAMERA_URL": "http://10.9.9.9",
                "ROVER_CONTROLLER_HOST": "10.8.8.8",
            },
        )
        self.assertEqual(stream, "http://10.1.2.3/stream")
        self.assertEqual(host, "10.4.5.6")

    # With no flags, the names from .env (or an export) are enough to start.
    def test_environment_is_used_when_flags_are_absent(self):
        stream, host = resolve_targets(
            None,
            None,
            {
                "ROVER_CAMERA_URL": "http://10.1.2.3/",
                "ROVER_CONTROLLER_HOST": "10.4.5.6",
            },
        )
        self.assertEqual(stream, "http://10.1.2.3/stream")
        self.assertEqual(host, "10.4.5.6")

    # Starting with neither a flag nor a saved address is an error, not a blank page.
    def test_missing_address_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_targets(None, "10.4.5.6", {})
        with self.assertRaises(ValueError):
            resolve_targets("http://10.1.2.3", None, {})
