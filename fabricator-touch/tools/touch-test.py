#!/usr/bin/env python3
import spidev
import time
import gpiod
from gpiod.line import Direction, Value

spi = spidev.SpiDev()
spi.open(0, 1)
spi.max_speed_hz = 1000000
spi.mode = 0

def read_channel(command):
    data = spi.xfer2([command, 0, 0])
    return ((data[1] << 8) | data[2]) >> 3 & 0xFFF

try:
    with gpiod.request_lines('/dev/gpiochip1', consumer='fabricator-touch-test', config={
        120: gpiod.LineSettings(direction=Direction.INPUT)
    }) as gpio:
        print('Touchscreen test started. Touch the screen; Ctrl+C to exit.')
        while True:
            if gpio.get_value(120) == Value.INACTIVE:
                x, y, z1, z2 = [read_channel(c) for c in (0xD0, 0x90, 0xB0, 0xC0)]
                print(f'X={x:4d} Y={y:4d} Z1={z1:4d} Z2={z2:4d}')
            time.sleep(0.05)
except KeyboardInterrupt:
    pass
finally:
    spi.close()
