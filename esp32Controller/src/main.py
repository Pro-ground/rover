import machine
import time

led = machine.Pin(2, machine.Pin.OUT, value=0)

ain1_front = machine.Pin(12, machine.Pin.OUT, value=0)
ain2_front = machine.Pin(13, machine.Pin.OUT, value=0)
bin1_front = machine.Pin(14, machine.Pin.OUT, value=0)
bin2_front = machine.Pin(27, machine.Pin.OUT, value=0)

ain1_back = machine.Pin(25, machine.Pin.OUT, value=0)
ain2_back = machine.Pin(26, machine.Pin.OUT, value=0)
bin1_back = machine.Pin(32, machine.Pin.OUT, value=0)
bin2_back = machine.Pin(33, machine.Pin.OUT, value=0)

def slow_blink():
    led.value(1)
    time.sleep(1)
    led.value(0)
    time.sleep(1)

def fast_blink():
    led.value(1)
    time.sleep(0.5)
    led.value(0)
    time.sleep(0.5)

def motor_forward():
    print("spinning forward")
    slow_blink()
    ain1_front.value(1)
    ain2_front.value(0)
    bin1_front.value(1)
    bin2_front.value(0)
    ain1_back.value(1)
    ain2_back.value(0)
    bin1_back.value(1)
    bin2_back.value(0)

def motor_backward():
    print("spinning backward")
    fast_blink()
    ain1_front.value(0)
    ain2_front.value(1)
    bin1_front.value(0)
    bin2_front.value(1)
    ain1_back.value(0)
    ain2_back.value(1)
    bin1_back.value(0)
    bin2_back.value(1)

def motor_stop():
    print("spinning stop")
    ain1_front.value(0)
    ain2_front.value(0)
    bin1_front.value(0)
    bin2_front.value(0)
    ain1_back.value(0)
    ain2_back.value(0)
    bin1_back.value(0)
    bin2_back.value(0)

try:
    motor_forward()
    time.sleep(3)

    motor_stop()
    time.sleep(1)

    motor_backward()
    time.sleep(3)

except Exception as exc:
    print("error:", exc)
    raise
finally:
    motor_stop()
    led.value(0)
