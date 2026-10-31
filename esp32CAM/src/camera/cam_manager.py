# camera: the firmware driver from the lemariva MicroPython image (init / capture / deinit).
import camera

# Freenove ESP32-WROVER CAM (same traces as Espressif WROVER-KIT).
# lemariva's camera.init() defaults to AI-Thinker (XCLK on 0, PWDN on 32), so probe fails here.
# d0 is Y2 through d7 is Y9. PWDN and RESET are unused on this board.
FREENOVE_WROVER_PINS = {
    "xclk": 21,
    "siod": 26,
    "sioc": 27,
    "d0": 4,
    "d1": 5,
    "d2": 18,
    "d3": 19,
    "d4": 36,
    "d5": 39,
    "d6": 34,
    "d7": 35,
    "vsync": 25,
    "href": 23,
    "pclk": 22,
    "pwdn": -1,
    "reset": -1,
}


# Owns one OV2640 session. Wraps the module API; this firmware has no camera.Camera class.
class Camera:
    # Remember how to init. Does not touch the sensor yet so WiFi can connect first.
    def __init__(
        self,
        camera_id=0,
        format=camera.JPEG,
        fb_location=camera.PSRAM,
        framesize=None,
        pins=None,
    ):
        self.camera_id = camera_id
        self.format = format
        self.fb_location = fb_location
        self.pins = FREENOVE_WROVER_PINS if pins is None else pins
        # Small default frame so JPEG + WiFi is less likely to brown out the board.
        if framesize is None and hasattr(camera, "FRAME_QVGA"):
            framesize = camera.FRAME_QVGA
        self.framesize = framesize

    # Power up the sensor on the Freenove pin map. Raises if the driver cannot start.
    def init(self):
        # Drop a half-open session from a previous failed probe so the GPIO ISR is not double-installed.
        try:
            camera.deinit()
        except Exception:
            pass
        kwargs = {
            "format": self.format,
            "fb_location": self.fb_location,
        }
        kwargs.update(self.pins)
        if hasattr(camera, "XCLK_10MHz"):
            kwargs["xclk_freq"] = camera.XCLK_10MHz
        camera.init(self.camera_id, **kwargs)
        if self.framesize is not None:
            camera.framesize(self.framesize)

    # Return one JPEG as bytes, or None if this shot failed. Does not start a hardware stream.
    def capture(self):
        try:
            buf = camera.capture()
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            print("Error during capture:", exc)
            return None
        if not buf:
            return None
        return buf

    # Shut the sensor down and init it again after a stall.
    def reset(self):
        print("Reinitialising camera...")
        camera.deinit()
        self.init()

    # Release the sensor so another init can run later.
    def deinit(self):
        camera.deinit()
