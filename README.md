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
