[English](README.md) | [Türkçe](README_tr.md)

# Lamzu Linux Battery Monitor

A native Linux battery monitor for Lamzu wireless mice (specifically tested on the LAMZU Atlantis OG V2 / Compx LAMZU 4K Receiver). 

Instead of relying on web drivers or CLI tools to check your battery, this daemon communicates with the mouse via raw HID commands and exposes a virtual battery device to the Linux kernel via UHID. This means your mouse battery will **automatically appear in your desktop environment's native battery widget** (e.g., KDE Plasma, GNOME) through UPower!

## Features
- **Native Integration:** Exposes the mouse battery directly to UPower and the kernel's `power_supply` subsystem.
- **Accurate Li-Ion Chemistry:** Uses a precise voltage-to-percentage discharge curve mapped for 3.7V Lithium-Ion batteries, completely bypassing the mouse's internal, fluctuating percentage calculations.
- **Charging Status:** Natively detects and displays the "Charging" state (utilizing Apple Magic Mouse AC status protocols for maximum Linux kernel compatibility).
- **Auto-Hide:** Automatically detects when the mouse goes to sleep, is turned off, or disconnected, and elegantly hides the battery from your system tray after 3 seconds. It recreates it instantly upon wake-up.
- **Fast & Lightweight:** A simple Python daemon that polls the battery every 2 seconds for real-time accuracy without draining system resources.
- **Wired & Wireless Support:** Seamlessly reads battery and charging states whether you are connected via the 4K Receiver or a direct USB cable.
- **No Root Needed for Daemon:** Uses `udev` rules to grant non-root access to the necessary `hidraw` and `uhid` devices.

## Supported Devices
- LAMZU Atlantis OG V2
- Other Lamzu mice using the Compx 4K Receiver (VID: `0x3554`, PID: `0xF510`)
*Other models might work but haven't been tested. If your mouse works, please open an issue/PR so it can be added to the list!*

## Installation

### Prerequisites
Make sure you have `python3` installed on your system.

### Automated Install
Simply run the install script:
```bash
./install.sh
```
This script will:
1. Copy the udev rules for the Lamzu receiver and `uhid`.
2. Reload udev rules and set permissions.
3. Installs the Python daemon to `/usr/local/bin/`.
4. Installs and starts the systemd system service.

*(You will be prompted for your sudo password to install the udev rules).*

### Manual Install
If you prefer to install manually:
1. Copy the udev rules:
   ```bash
   sudo cp udev/*.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules && sudo udevadm trigger
   sudo chmod 0666 /dev/uhid
   ```
   ```bash
   sudo chmod +x src/lamzu-battery-monitor.py
   sudo cp src/lamzu-battery-monitor.py /usr/local/bin/
   ```
3. Copy and enable the systemd service:
   ```bash
   sudo cp systemd/lamzu-battery.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now lamzu-battery.service
   sudo systemctl restart lamzu-battery.service
   ```

## How it works
Lamzu mice use a proprietary HID feature report (Report ID 0x08) to request the battery status. The Linux kernel's `hid-generic` driver does not know how to map this to the `power_supply` subsystem.
This daemon:
1. Auto-detects the mouse's `/dev/hidraw*` interface.
2. Sends the exact 17-byte command to request the battery voltage.
3. Creates a virtual HID device via `/dev/uhid` using a standard `Generic Device Controls -> Battery Strength` descriptor (along with charging AC states).
4. Translates the proprietary raw millivolt (mV) response into a reliable percentage using a strict Li-Ion curve and sends a `UHID_GET_REPORT_REPLY` to the kernel.
5. The kernel automatically creates a `power_supply` device, which `UPower` picks up.

## Acknowledgements
Thanks to the reverse engineering work done on the [lamzu-cfg](https://github.com/LeadSun/lamzu-cfg) project, which helped uncover the specific byte sequences and checksum algorithms used by Lamzu's firmware.
