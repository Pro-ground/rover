# Rover

A 4-wheel skid-steer ground rover built as a learning platform for autonomous navigation, sensor fusion, and remote control. Designed as a modular learning project covering embedded systems, motor control, wireless communication, and perception.

## Overview

This rover is a compact, 4-wheel independent drive platform capable of:

Full autonomous driving capability: motor control, sensor polling, and navigation logic.  
**Manual remote control** via WiFi joystick/keyboard from a PC.  
**Live video streaming** from an on-board ESP32-CAM
**GPS waypoint navigation** for autonomous outdoor driving
**Obstacle avoidance** using ultrasonic sensor data
**Long-range telemetry** via LoRa (1–10km) for remote monitoring and command
**Skid-steer maneuvering**: forward, reverse, pivot turns, and differential steering 
**WiFi networking** for joystick control and telemetry from a PC  
**Bluetooth** for local wireless control

The controller runs MicroPython on an ESP32. A page on the laptop shows the camera and sends wheel speeds to the controller over UDP. The camera board runs a separate C++ program, built with PlatformIO, that serves a live HTTP video stream.

## Capabilities

| Capability | Status |
|---|---|
| WiFi remote control | Localhost page on this PC |
| Live camera feed | Working on the CAM board (HTTP stream) |
| GPS navigation | Planned |
| Obstacle avoidance | Planned |
| LoRa telemetry | Planned |
| Autonomous waypoint driving | Planned |

## Hardware

## Actuation

- **Main Controller:** ESP32 CH340 Type-C Development Board
- **Camera:** Freenove ESP32-CAM (8MB PSRAM)
- **Motor Drivers:** 2× DRV8833 Dual H-Bridge (4-wheel skid steer)
- **Motors:** 4× 3–6V DC TT Motors (200 RPM)
- **GPS:** U-blox NEO-6M
- **Ultrasonic Sensor:** HC-SR04
- **LoRa:** SX1276 (868/915MHz)
- **Power:** Lipo Battery 5200mAh 7.4V 50C T Plug, TP4056 charger, DC-DC buck converter (5V/3A), XT60 connector

## Software

- **1.5A continuous, 2.2A peak** per channel — comfortably handles TT motor stall current (~1A)
- Direction control + PWM speed per channel
- Enables forward, reverse, left/right turn, pivot turn, and differential steering
- Two motors per board share a thermal budget — adequate for continuous operation at TT motor current levels

### Firmware

- **Controller:** MicroPython. The app is `esp32Controller/src/main.py`. Shared Wi-Fi helpers live in `shared/wifi/`.
- **CAM:** C++ (Arduino framework) in `esp32CAM/`, built and uploaded with PlatformIO. It starts the OV2640, joins a saved network, and serves a browser page with an MJPEG stream at `/stream`. The network name and password are stored in the chip’s NVS, not in the source.

## Development

Two boards, two jobs, two toolchains.

- **Controller** (ESP32 CH340): motors and sensors. MicroPython. Python files live in git; the interpreter is a firmware image you flash once (or after a brick). Wi-Fi credentials stay on the device as `wifi.dat` and are never copied from this repo.
- **CAM** (Freenove ESP32-CAM with PSRAM): the camera. C++ built with [PlatformIO](https://platformio.org/). There is no MicroPython image and no `deploy.sh` for this board. The sketch asks for the network over serial once, then keeps the name and password in the chip’s NVS. A normal upload leaves that storage in place.

Commands below assume a bash shell and are meant to be copied onto any machine. `$PORT` is the serial device for the board you are talking to right now. Examples: Linux `/dev/ttyUSB0` or `/dev/ttyACM0`, macOS `/dev/cu.usbserial-*` or `/dev/cu.wchusbserial*`, Windows `COM3`. Do not assume `/dev/ttyUSB0` when both boards are plugged in. Set it again when you switch boards.

On Linux your user must be in the `dialout` group (`sudo usermod -aG dialout $USER`, then log out and back in). Use a **data** USB cable.

### PlatformIO on the CAM

Install the PlatformIO CLI with `pip install platformio`, or install the PlatformIO IDE extension. The commands use `pio`. If the shell cannot find it, the IDE install’s binary is `$HOME/.platformio/penv/bin/pio` on Linux and macOS, and `%USERPROFILE%\.platformio\penv\Scripts\pio.exe` on Windows. Call that path, or add its directory to `PATH`.

List serial ports and set `PORT` to the CAM. With both boards plugged in, the descriptions in this list are what separate them:

```bash
pio device list
export PORT=/dev/ttyUSB0
```

Run the rest from the CAM project so PlatformIO reads `esp32CAM/platformio.ini`. The first build downloads the Espressif toolchain; later builds reuse it.

```bash
cd esp32CAM
```

**Build and upload.** This replaces the camera program. It does not erase the saved Wi-Fi.

```bash
pio run -t upload --upload-port "$PORT"
```

`pio run` alone compiles and does not touch the board. Close the serial monitor before uploading; it holds the same port.

CAM serial notes, for upload and for the erase command below:

- Disconnect extra UART wiring first. Those pins share the bootloader serial path, so a second UART on TX/RX often makes the upload fail.
- If the chip does not enter download mode, hold **IO0** low (BOOT), tap reset, and retry. Release IO0 after the tool connects.

**Serial monitor.** This is the connection between your computer and the running sketch. `115200` matches `Serial.begin` in the sketch and `monitor_speed` in `platformio.ini`. `--echo` prints what you type locally, so you can see the network name. The board itself does not repeat the password.

```bash
pio device monitor --port "$PORT" --baud 115200 --echo
```

Open the monitor, then press **reset** on the board. The prompt and the “camera ready” line are printed only at startup, so a monitor attached later will sit there until the next reset.

- Nothing saved yet: the board asks for the network name (1–32 characters), then the password (8–63 characters). They are stored on the chip and reused on later boots.
- Joined: the log ends with `Camera Ready! Use 'http://<address>'`. Open that URL in a browser on the same network. The page shows the live stream from `/stream`.
- **Ctrl-C** closes the monitor.

**Change or forget the network** after one has been saved, including while the board is still trying to join. In that same monitor, type this and press Enter. The board clears its saved network and reboots into the prompt. During the very first prompt, before anything is stored, the same line only cancels what you are typing:

```text
wifi-clear
```

**Erase the NVS partition from the PC** when the sketch cannot run, or when you want the stored network gone without using the serial command. On the default Arduino partition table for this 4MB board, NVS starts at `0x9000` and is `0x5000` bytes (20 KiB). That is the region `Preferences` uses for the network name and password. The command erases only that region, not the uploaded program. Those two numbers belong to the default table (`nvs` at `0x9000`, size `0x5000`). If `platformio.ini` is later given a different partition table, read the new NVS offset and size before reusing this command.

```bash
pio pkg exec -p tool-esptool -- esptool --chip esp32 --port "$PORT" erase-region 0x9000 0x5000
```

Reset the board, open the monitor again, and enter the network.

### Controller toolchain

The controller uses `esptool` and `mpremote` from the project virtualenv, not PlatformIO. `requirements.txt` also includes the control page. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Find the controller’s port, then point `PORT` at it:

```bash
ls /dev/ttyUSB* /dev/ttyACM*
.venv/bin/mpremote connect list
export PORT=/dev/ttyUSB0
```

`id:…` values from `mpremote connect list` are valid in `PORT`.

### Flash MicroPython (controller only)

Flashing replaces the MicroPython **interpreter**. It is not how you push a Python change. Erase first, then write the image.

Use a generic image from [ESP32 / WROOM](https://micropython.org/download/ESP32_GENERIC/), for example `ESP32_GENERIC-20260824-v1.29.0.bin` (classic ESP32 / WROOM, no extra PSRAM):

```bash
.venv/bin/esptool --chip esp32 --port "$PORT" erase-flash
.venv/bin/esptool --chip esp32 --port "$PORT" --baud 460800 write-flash 0x1000 ESP32_GENERIC-20260824-v1.29.0.bin
```

After a successful write, reset the board. You should get a MicroPython REPL.

### Mount a folder (controller, iterate without copying)

`mpremote mount` exposes a laptop folder to the board as `/remote` over USB. Save in the editor, then soft-reset so the board re-imports those files. Nothing is written to flash until you deploy.

Mount the controller’s `src/` tree (that is where `main.py` lives). From the repository root:

```bash
.venv/bin/mpremote connect "$PORT" mount esp32Controller/src repl
```

In the REPL, **Ctrl-D** soft-resets and runs `main.py` from the mounted folder. If `main.py` is already looping at boot, use **Ctrl-A**, **Ctrl-D**, **Ctrl-B** so the mount can reattach, then Ctrl-D again.

`shared/wifi` is not inside `src/`. Deploy wifi to `:lib/wifi` once (see below), or the board will not `import wifi` while only `src/` is mounted.

Unplug USB or exit `mpremote` and the mount is gone. For a rover that must boot without a PC, deploy.

### Deploy controller code (copy onto flash)

`esp32Controller/deploy.sh` copies that board’s payload and leaves `wifi.dat` alone. It reads `$PORT`. From the repository root (if the shell is still in `esp32CAM`, `cd ..` first):

```bash
./esp32Controller/deploy.sh
```

What lands on the controller:

| In the repo | On the board |
|---|---|
| `esp32Controller/src/main.py` | `/main.py` |
| `shared/wifi/` | `/lib/wifi/` |
| `wifi.dat` (created on the board by the setup portal) | left untouched |

After deploy, reset the board. It will run `/main.py` from flash on every boot. The motors stay off until a drive command arrives.

### Control surface

The laptop page shows the camera stream and drives while a key, an on-screen button, or an Xbox control is held. Releasing them stops the rover. Closing the tab does too. The controller also stops if no speed packet arrives for about a quarter of a second.

The control page uses the same virtualenv as the controller tools. If `requirements.txt` was not installed with that venv, run this from the repository root:

```bash
.venv/bin/pip install -r requirements.txt
```

Both boards join the same network as the laptop. On the camera serial log, copy the origin from `Camera Ready! Use 'http://<address>'` — do not include `/stream`. On the controller serial log, copy the IP from `controller address <ip>`. Put those in a file named `.env` in the repository root:

```text
ROVER_CAMERA_URL=http://192.168.1.20
ROVER_CONTROLLER_HOST=192.168.1.21
```

`.env` is not committed. From the repository root:

```bash
.venv/bin/python -m control_surface
```

`--camera-url` and `--controller-host` override `.env` for a single run. The same two names, if already exported in the shell, override the file.

The process listens only on `http://127.0.0.1:8765`, opens that page, and sends speeds to the controller on UDP port 9000. A second browser tab is refused while one tab is already driving.

Deploy the controller with `./esp32Controller/deploy.sh` before expecting those packets. The camera firmware is unchanged.

