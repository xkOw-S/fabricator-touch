# Fabricator Touch v1.0

**JamaicaBoys Engineering** — Raspberry Pi-style 3.5-inch SPI LCD and resistive touchscreen on Orange Pi 3 LTS, without modifying the display or rebuilding the kernel.

## Hardware and validation

- Orange Pi 3 LTS V1.4, Allwinner H6; Armbian Debian 13 ARM64, kernel 6.18.65-current-sunxi64.
- Generic 480×320 TFT35A-style display, ILI9486 LCD and XPT2046 resistive touch.
- LCD uses Linux FBTFT (`fb_ili9486`) and custom panel initialization. Touch uses SPI through spidev, GPIO polling and Linux uinput.
- On the original Fabricator, LCD console, raw touch coordinates, evtest press/release/drag and systemd service startup were observed working. Approximately 45 updates/second during drag. Graphical application integration and reboot persistence of the combined installation have not yet been verified.
- This distribution is reconstructed from the working development session, not a byte-for-byte export from the board. The service path has been made independent of the original user's home directory. Test on a spare system or keep SSH/HDMI recovery available.

## Why a userspace driver?

The header's touch IRQ pin PD24 does not expose a hardware interrupt on the tested H6 pinctrl driver. The standard ADS7846 driver failed to probe with EINVAL (-22). PD24 still works as a GPIO input. Polling its active-low signal and reading the XPT2046 via SPI avoids the need for hardware rewiring. The driver filters five samples using a median and reports absolute single-touch events via uinput.

## Header mapping (tested configuration)

| Physical pin | Signal | H6 GPIO |
|---|---|---|
| 11 | Touch IRQ (polled) | PD24 |
| 18 | LCD DC | PD16 |
| 19 | MOSI | PH5 |
| 21 | MISO | PH6 |
| 22 | LCD reset | PD21 |
| 23 | SCLK | PH4 |
| 24 | LCD CS0 | PH3 |
| 26 | Touch CS1 | PL8 |

Power off before attaching or removing the display. Verify the header pinout, power and signal voltages against your particular board and display; similar-looking displays may differ. The Linux SPI bus is numbered 0 on the tested installation even though the DT controller is `spi1`.

## Installation

Use a shell in the extracted repository. Do not apply a Raspberry Pi installer to an Orange Pi. Back up your boot configuration and any existing custom overlay with the same name before proceeding. This changes the SPI1 controller and blacklists the competing ILI9486 DRM module globally; do not use unchanged if another device needs that module or SPI bus.

```sh
sudo apt install device-tree-compiler kmod gpiod evtest python3-spidev python3-evdev python3-libgpiod
sudo cp -n /boot/armbianEnv.txt /boot/armbianEnv.txt.fabricator-backup
sudo install -m 0644 overlay/fabricator-display.conf /etc/modprobe.d/fabricator-display.conf
sudo armbian-add-overlay overlay/fabricator-tft35.dts
sudo update-initramfs -u
sudo reboot
```

After reboot, confirm `user_overlays` in `/boot/armbianEnv.txt` contains `fabricator-tft35`. Check:

```sh
cat /sys/class/graphics/fb*/name
ls -l /dev/spidev*
sudo dmesg | grep -Ei 'ili9486|spi|framebuffer'
sudo modprobe uinput
sudo gpioget -c gpiochip1 120
sudo python3 tools/touch-test.py
```

Expected: `fb_ili9486`, `/dev/spidev0.1`, and raw coordinates when touching. GPIO should read active at rest and inactive when pressed. If numbering differs, inspect `gpioinfo` for PD24 and SPI sysfs before changing the Python constants. Requires libgpiod Python API v2, not v1. `armbian,spi-dev` must be supported by the installed kernel.

## Calibration and service

With no touch service running, run the raw diagnostic and record top-left, top-right, bottom-left, bottom-right and center. Adjust X_MIN/MAX and Y_MIN/MAX in `fabricator-touch.py`; this panel uses normal X and inverted Y. The existing values are for the original panel and may require adjustment. Center accuracy is approximate with linear calibration.

Test manually with `sudo python3 fabricator-touch.py`, then run `sudo evtest` in another shell and select Fabricator Touchscreen. Stop the manual driver before enabling the service. Coordinates should span 0–479 and 0–319, with BTN_TOUCH 1 on press and 0 on release.

```sh
sudo install -d -m 0755 /opt/fabricator-touch
sudo install -m 0644 fabricator-touch.py /opt/fabricator-touch/fabricator-touch.py
sudo install -m 0644 systemd/fabricator-touch.modules.conf /etc/modules-load.d/fabricator-touch.conf
sudo install -m 0644 systemd/fabricator-touch.service /etc/systemd/system/fabricator-touch.service
sudo systemctl daemon-reload
sudo systemctl enable --now fabricator-touch
systemctl status fabricator-touch --no-pager
sudo journalctl -u fabricator-touch -n 20 --no-pager
```

Root is used for SPI/GPIO/uinput access; the deployed script is root-owned. Do not run the diagnostic concurrently with the service. After reboot, verify the service and evtest again.

## Recovery / uninstall

```sh
sudo systemctl disable --now fabricator-touch
sudo rm -f /etc/systemd/system/fabricator-touch.service /etc/modules-load.d/fabricator-touch.conf
sudo systemctl daemon-reload
sudo rm -f /etc/modprobe.d/fabricator-display.conf
```

Remove only the `fabricator-tft35` token from `user_overlays` in `/boot/armbianEnv.txt` (or restore your backup if no other changes were made). Remove the installed overlay file `/boot/overlay-user/fabricator-tft35.dtbo` if present and not previously owned by another installation. Run `sudo update-initramfs -u` and reboot. Remove `/opt/fabricator-touch` if no longer needed. If boot fails, edit the boot environment from recovery media.

## Credits and release status

The LCD initialization values were recovered from the original `tft35a` overlay on a Raspberry Pi. A matching overlay family is distributed by [goodtft/LCD-show](https://github.com/goodtft/LCD-show/blob/master/usr/tft35a-overlay.dtb); the exact provenance and license of the original binary have not been independently verified. Linux FBTFT, spidev, uinput, libgpiod and python-evdev are external dependencies, not bundled here. See LICENSE-NOTES.md before making the repository public.

OctoPrint/OctoDash, desktop configuration and printer settings are outside this release.
