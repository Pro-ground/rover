# unittest: checks the startup URL rules without opening a socket or a browser.
import unittest

# server: camera origin becomes the image URL, and the host argument stays a host.
from control_surface.server import camera_stream_url, controller_host, render_page


# The page is filled in from the command line. These lock that stamp.
class AddressTests(unittest.TestCase):
    # The command receives the camera origin. The image tag needs /stream on that origin.
    def test_origin_gains_a_stream_path(self):
        self.assertEqual(camera_stream_url("http://10.1.2.3"), "http://10.1.2.3/stream")
        self.assertEqual(
            camera_stream_url("http://10.1.2.3:81/"),
            "http://10.1.2.3:81/stream",
        )

    # A full stream URL, or a port stuffed into the controller host, would point at the wrong place.
    def test_stream_path_and_empty_host_are_rejected(self):
        with self.assertRaises(ValueError):
            camera_stream_url("http://10.1.2.3/stream")
        with self.assertRaises(ValueError):
            camera_stream_url("10.1.2.3")
        with self.assertRaises(ValueError):
            controller_host("http://10.1.2.3")
        with self.assertRaises(ValueError):
            controller_host("10.1.2.3:9000")

    # The served HTML already contains the image URL. The placeholder must not leak through.
    def test_page_contains_the_stream_url_once(self):
        page = render_page("http://10.1.2.3/stream")
        self.assertIn('src="http://10.1.2.3/stream"', page)
        self.assertIn("rotate(90deg)", page)
        self.assertNotIn("{{stream_url}}", page)

    # A quote in the URL stays inside the src attribute as text.
    def test_quote_in_a_url_cannot_break_the_attribute(self):
        page = render_page('http://cam.test/stream"')
        self.assertIn("http://cam.test/stream&quot;", page)
        self.assertNotIn('stream"', page)
