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

The rover runs MicroPython firmware on an ESP32 and communicates with a PC control surface over WiFi (WebSocket).

## Capabilities

| Capability | Status |
|---|---|
| WiFi remote control | Planned |
| Live camera feed | Planned |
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
- **Power:** 18650 Li-ion cell(s), TP4056 charger, DC-DC buck converter (5V/3A), XT60 connector

## Software

- **1.5A continuous, 2.2A peak** per channel — comfortably handles TT motor stall current (~1A)
- Direction control + PWM speed per channel
- Enables forward, reverse, left/right turn, pivot turn, and differential steering
- Two motors per board share a thermal budget — adequate for continuous operation at TT motor current levels

### Firmware (ESP32)

MicroPython running on ESP32 with modular firmware.

## Development

Two boards, two jobs: the **controller** (ESP32 CH340) runs motors and sensors; the **CAM** (Freenove ESP32-CAM with PSRAM) runs the camera. Python app files live in git. MicroPython itself is a firmware image you flash once (or after a brick). Credentials stay on the device as `wifi.dat` and are never copied from this repo.

Use the project venv so you get a complete `esptool` and `mpremote`:

```bash
cd ~/Code/robotics/rover
python3 -m venv .venv
source .venv/bin/activate
pip install esptool mpremote
```

Your user must be in the `dialout` group (`sudo usermod -aG dialout $USER`, then log out and back in). Plug in a **data** USB cable and find the port:

```bash
ls /dev/ttyUSB* /dev/ttyACM*
.venv/bin/mpremote connect list
```

Set `PORT` explicitly. Do not assume `/dev/ttyUSB0` when both boards are plugged in.

### Flash the board

Flashing replaces the MicroPython **interpreter**. It is not how you push a Python change. Erase first, then write the image for that board.

**Controller** (classic ESP32 / WROOM, no extra PSRAM). Use a generic image from [ESP32 / WROOM](https://micropython.org/download/ESP32_GENERIC/), for example `ESP32_GENERIC-20260824-v1.29.0.bin`:

```bash
.venv/bin/esptool --chip esp32 --port "$PORT" erase-flash
.venv/bin/esptool --chip esp32 --port "$PORT" --baud 460800 write-flash 0x1000 ESP32_GENERIC-20260824-v1.29.0.bin
```

**CAM.** Stock MicroPython has no `import camera`. This board uses the compiled firmware from [lemariva/micropython-camera-driver](https://github.com/lemariva/micropython-camera-driver), which adds OV2640 support (PSRAM framebuffer). Download a `.bin` from that repo’s `firmware` folder (this project has used `micropython_camera_feeeb5ea3_esp32_idf4_4.bin`). Firmware images are gitignored; keep a local copy under `esp32CAM/`.

```bash
.venv/bin/esptool --chip esp32 --port "$PORT" erase-flash
.venv/bin/esptool --chip esp32 --port "$PORT" write-flash -z 0x1000 micropython_camera_feeeb5ea3_esp32_idf4_4.bin
```

CAM-specific notes:

- Disconnect extra UART wiring to the CAM before flashing. Those pins share the bootloader serial path; a second UART on TX/RX will often make `esptool` fail even if a running `main.py` still prints.
- Many CAM boards need **IO0 held low** (BOOT) through reset if auto-download does not work. Release IO0 after the chip connects.
- After a successful write, reset the board. You should get a MicroPython REPL. On the CAM, `import camera` must succeed.

More detail on that camera firmware is in the [driver README](https://github.com/lemariva/micropython-camera-driver) and the [install tutorial](https://lemariva.com/blog/2022/01/micropython-upgraded-support-cameras-m5camera-esp32-cam-etc).

### Mount a folder (iterate without copying)

`mpremote mount` exposes a laptop folder to the board as `/remote` over USB. Save in the editor, then soft-reset so the board re-imports those files. Nothing is written to flash until you deploy.

Mount the board’s `src/` tree (that is where `main.py` and, on the CAM, `camera/` live):

```bash
.venv/bin/mpremote connect "$PORT" mount esp32CAM/src repl
.venv/bin/mpremote connect "$PORT" mount esp32Controller/src repl
```

In the REPL, **Ctrl-D** soft-resets and runs `main.py` from the mounted folder. If `main.py` is already looping at boot, use **Ctrl-A**, **Ctrl-D**, **Ctrl-B** so the mount can reattach, then Ctrl-D again.

`shared/wifi` is not inside `src/`. Deploy wifi to `:lib/wifi` once (see below), or the board will not `import wifi` while only `src/` is mounted.

Unplug USB or exit `mpremote` and the mount is gone. For a rover that must boot without a PC, deploy.

### Deploy code (copy onto flash)

Each board folder has a script that copies **that** board’s payload and leaves `wifi.dat` alone. `PORT` is required.

```bash
PORT=/dev/ttyUSB0 ./esp32CAM/deploy.sh
PORT=/dev/ttyACM0 ./esp32Controller/deploy.sh
```

What lands on the device:

| In the repo | On the board |
|---|---|
| `esp32CAM/src/main.py` or `esp32Controller/src/main.py` | `/main.py` |
| `shared/wifi/` | `/lib/wifi/` |
| `esp32CAM/src/camera/` (CAM only) | `/camera/` |
| `wifi.dat` (created on the board by the setup portal) | left untouched |

The built-in `camera` module still comes from the lemariva firmware. `esp32CAM/src/camera/` is the Python wrapper around it. `id:…` values from `mpremote connect list` are valid in `PORT`.

After deploy, reset the board. It will run `/main.py` from flash on every boot.

