#!/usr/bin/env python3
# Fabricator Touch v1.0 — JamaicaBoys Engineering
import time
import spidev
import gpiod
import logging
from statistics import median
from gpiod.line import Direction, Value
from evdev import UInput, AbsInfo, ecodes as e

WIDTH = 480
HEIGHT = 320
X_MIN = 300
X_MAX = 3830
Y_MIN = 310
Y_MAX = 3750
GPIO_CHIP = "/dev/gpiochip1"
GPIO_LINE = 120
POLL_INTERVAL = 0.02
MIN_PRESSURE = 100
SAMPLES = 5

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))

def calibrate(x, y):
    px = int((x - X_MIN) * (WIDTH - 1) / (X_MAX - X_MIN))
    py = int((Y_MAX - y) * (HEIGHT - 1) / (Y_MAX - Y_MIN))
    return clamp(px, 0, WIDTH - 1), clamp(py, 0, HEIGHT - 1)

spi = spidev.SpiDev()
spi.open(0, 1)
spi.max_speed_hz = 1000000
spi.mode = 0

def read_channel(command):
    data = spi.xfer2([command, 0, 0])
    return (((data[1] << 8) | data[2]) >> 3) & 0xFFF

def read_touch():
    samples = []
    for _ in range(SAMPLES):
        x = read_channel(0xD0)
        y = read_channel(0x90)
        z1 = read_channel(0xB0)
        if z1 >= MIN_PRESSURE and 0 < x < 4095 and 0 < y < 4095:
            samples.append((x, y))
    if len(samples) < 3:
        return None
    return calibrate(median([s[0] for s in samples]), median([s[1] for s in samples]))

capabilities = {
    e.EV_KEY: [e.BTN_TOUCH],
    e.EV_ABS: [
        (e.ABS_X, AbsInfo(0, 0, WIDTH - 1, 0, 0, 0)),
        (e.ABS_Y, AbsInfo(0, 0, HEIGHT - 1, 0, 0, 0)),
    ],
}
pressed = False
try:
    with UInput(capabilities, name="Fabricator Touchscreen", bustype=e.BUS_SPI,
                input_props=[e.INPUT_PROP_DIRECT]) as ui:
        with gpiod.request_lines(GPIO_CHIP, consumer="fabricator-touch", config={
            GPIO_LINE: gpiod.LineSettings(direction=Direction.INPUT)
        }) as gpio:
            logging.info("Fabricator Touch v1.0 iniciado")
            while True:
                touching = gpio.get_value(GPIO_LINE) == Value.INACTIVE
                if touching:
                    coords = read_touch()
                    if coords is not None:
                        x, y = coords
                        if not pressed:
                            ui.write(e.EV_KEY, e.BTN_TOUCH, 1)
                            pressed = True
                        ui.write(e.EV_ABS, e.ABS_X, x)
                        ui.write(e.EV_ABS, e.ABS_Y, y)
                        ui.syn()
                elif pressed:
                    ui.write(e.EV_KEY, e.BTN_TOUCH, 0)
                    ui.syn()
                    pressed = False
                time.sleep(POLL_INTERVAL)
except KeyboardInterrupt:
    logging.info("Fabricator Touch terminado")
finally:
    spi.close()
