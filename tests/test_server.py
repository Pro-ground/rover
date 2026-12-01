# asyncio: the test waits for UDP packets that the server sends on its own clock.
import asyncio

# socket: a local UDP listener stands in for the controller board.
import socket

# unittest: runs the page server in memory, with no browser and no rover.
import unittest

# AioHTTPTestCase: starts the app on an ephemeral port and hands back a test client.
from aiohttp.test_utils import AioHTTPTestCase

# DriveHub / UdpDrive / create_app: the same objects the startup command wires together.
from control_surface.server import DriveHub, UdpDrive, create_app


# One browser drives, packets match the keys it holds, and a second socket is refused.
class ServerTests(AioHTTPTestCase):
    # Point the hub at a UDP socket this test owns, instead of a real controller.
    async def get_application(self):
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", 0))
        self.udp.setblocking(False)
        port = self.udp.getsockname()[1]
        self.link = UdpDrive("127.0.0.1", port)
        self.hub = DriveHub(self.link)
        return create_app("<!DOCTYPE html><title>rover</title>", self.hub)

    # Close the stand-in controller after the app has dropped its driving socket.
    async def asyncTearDown(self):
        await super().asyncTearDown()
        self.link.close()
        self.udp.close()

    # Read datagrams until one matches, or the wait expires.
    async def _until(self, predicate):
        found = []
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 1.0
        while loop.time() < deadline:
            try:
                data, _addr = self.udp.recvfrom(64)
            except BlockingIOError:
                await asyncio.sleep(0.02)
                continue
            text = data.decode("ascii")
            found.append(text)
            if predicate(text):
                return found
        return found

    # The served document is the HTML the app was given.
    async def test_index(self):
        response = await self.client.get("/")
        text = await response.text()
        self.assertEqual(response.status, 200)
        self.assertIn("<title>rover</title>", text)

    # Forward while held, stop after the tab closes, and no second driver.
    async def test_drive_stop_and_refuse_second_tab(self):
        first = await self.client.ws_connect("/drive")
        await first.send_str(
            '{"keys":["KeyW"],"pointer":[],"axes":null,"padButtons":[]}'
        )
        driving = await self._until(lambda text: text.startswith("1.0000 1.0000"))
        self.assertIn("1.0000 1.0000", driving)

        second = await self.client.ws_connect("/drive")
        message = await second.receive_json()
        self.assertEqual(message, {"type": "error", "message": "already driving"})

        await first.close()
        stopped = await self._until(lambda text: text.startswith("0.0000 0.0000"))
        self.assertTrue(any(text.startswith("0.0000 0.0000") for text in stopped))


# Allow this file to be run directly as well as discovered with the other tests.
if __name__ == "__main__":
    unittest.main()
