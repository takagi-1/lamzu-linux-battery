#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "=== Lamzu Linux Battery Monitor Installer ==="

# 1. Install Udev Rules (optional for system service, but good to have)
echo "[1/4] Installing udev rules (requires sudo)..."
sudo cp udev/99-lamzu.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
echo "Udev rules installed."

# 2. Install Daemon
echo "[2/4] Installing Python daemon..."
sudo cp src/lamzu-battery-monitor.py /usr/local/bin/
sudo chmod +x /usr/local/bin/lamzu-battery-monitor.py
echo "Daemon installed to /usr/local/bin/lamzu-battery-monitor.py"

# 3. Install Systemd Service
echo "[3/4] Installing systemd system service..."
sudo cp systemd/lamzu-battery.service /etc/systemd/system/
echo "Systemd service installed."

# 4. Enable and Start
echo "[4/4] Enabling and starting service..."
sudo systemctl daemon-reload
sudo systemctl enable --now lamzu-battery.service
sudo systemctl restart lamzu-battery.service

echo "=== Installation Complete! ==="
echo "You can check the service status with: systemctl status lamzu-battery.service"
echo "Your Lamzu mouse battery should now appear in your desktop's battery widget."
