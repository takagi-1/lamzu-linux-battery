#!/usr/bin/env python3
import os
import struct
import time
import select

UHID_CREATE2 = 11
UHID_INPUT2 = 12
UHID_DESTROY = 1
UHID_GET_REPORT = 9
UHID_GET_REPORT_REPLY = 10
UHID_DEVICE = "/dev/uhid"

REPORT_ID = 0x08

# Apple specific battery AC status descriptor
HID_RDESC = bytes([
    0x05, 0x01,        # Usage Page (Generic Desktop)
    0x09, 0x02,        # Usage (Mouse)
    0xA1, 0x01,        # Collection (Application)
    
    0x85, 0x01,        #   Report ID (1)
    
    # Battery Percentage
    0x05, 0x06,        #   Usage Page (Generic Device Controls)
    0x09, 0x20,        #   Usage (Battery Strength)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x64,        #   Logical Maximum (100)
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x02,        #   Input (Data, Var, Abs)
    
    # Apple specific battery AC status
    0x05, 0x85,        #   Usage Page (Battery System)
    0x09, 0x44,        #   Usage (Charging)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x01,        #   Logical Maximum (1)
    0x75, 0x01,        #   Report Size (1)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x02,        #   Input (Data, Var, Abs)
    
    0x09, 0x45,        #   Usage (Discharging)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x01,        #   Logical Maximum (1)
    0x75, 0x01,        #   Report Size (1)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x02,        #   Input (Data, Var, Abs)
    
    # Padding (6 bits to align to byte)
    0x75, 0x06,        #   Report Size (6)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x03,        #   Input (Const, Var, Abs)
    
    # Feature report for battery
    0x85, 0x01,        #   Report ID (1)
    0x05, 0x06,        #   Usage Page (Generic Device Controls)
    0x09, 0x20,        #   Usage (Battery Strength)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x64,        #   Logical Maximum (100)
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x01,        #   Report Count (1)
    0xB1, 0x02,        #   Feature (Data, Var, Abs)
    
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x01,        #   Report Count (1)
    0xB1, 0x03,        #   Feature (Const, Var, Abs)
    
    0xC0               # End Collection
])

def checksum(data):
    s = 171
    for b in data:
        s = (s + b) & 0xFF
    return (0 - s) & 0xFF

def create_uhid_device(fd, name, rd_data):
    fmt = "<I 128s 64s 64s H H I I I I 4096s"
    req = struct.pack(fmt,
        UHID_CREATE2,
        name.encode('utf-8'),
        b"lamzu-battery-phys",
        b"lamzu-battery-uniq",
        len(rd_data),
        3, # BUS_USB
        0x3554, # VID
        0xF510, # PID
        0,
        0,
        rd_data
    )
    req = req.ljust(4380, b'\x00')
    os.write(fd, req)

def destroy_uhid_device(fd):
    fmt = "<I 4376s"
    req = struct.pack(fmt, UHID_DESTROY, b'\x00' * 4376)
    os.write(fd, req)

def send_battery_input(fd, percentage, charging):
    if percentage is None:
        return
    fmt = "<I H 4096s"
    discharging = not charging
    flags = (1 if charging else 0) | ((1 if discharging else 0) << 1)
    percentage = max(0, min(100, percentage))
    data = bytes([1, percentage, flags])
    req = struct.pack(fmt, UHID_INPUT2, len(data), data)
    req = req.ljust(4380, b'\x00')
    os.write(fd, req)

def send_get_report_reply(fd, req_id, percentage, charging):
    if percentage is None:
        return
    fmt = "<I I H H 4096s"
    discharging = not charging
    flags = (1 if charging else 0) | ((1 if discharging else 0) << 1)
    percentage = max(0, min(100, percentage))
    data = bytes([1, percentage, flags])
    req = struct.pack(fmt, UHID_GET_REPORT_REPLY, req_id, 0, len(data), data)
    req = req.ljust(4380, b'\x00')
    os.write(fd, req)

def read_battery_from_hidraw(last_pct, last_voltage):
    if not os.path.exists('/sys/class/hidraw'):
        return None

    # Packet to read battery status (voltage & percentage)
    packet_volt = bytearray(16)
    packet_volt[0] = REPORT_ID
    packet_volt[1] = 0x04
    packet_volt = bytes(packet_volt) + bytes([checksum(bytes(packet_volt))])
    
    for dev in sorted(os.listdir('/sys/class/hidraw')):
        uevent_path = f'/sys/class/hidraw/{dev}/device/uevent'
        try:
            if not os.path.exists(uevent_path):
                continue
            with open(uevent_path) as f:
                content = f.read().upper()
                if 'LAMZU' not in content:
                    continue
        except Exception:
            continue
            
        hidraw_path = f'/dev/{dev}'
        try:
            fd = os.open(hidraw_path, os.O_RDWR | os.O_NONBLOCK)
            try:
                try:
                    while True: os.read(fd, 256)
                except Exception:
                    pass
                os.set_blocking(fd, True)
                
                voltage = last_voltage
                charging = False
                pct = None
                
                try:
                    os.write(fd, packet_volt)
                except OSError as e:
                    if e.errno == 32: # Broken pipe in wired mode
                        import fcntl
                        try:
                            # HIDIOCSFEATURE(16)
                            fcntl.ioctl(fd, 0xC0104806, packet_volt)
                        except Exception:
                            continue
                    else:
                        continue
                        
                r, _, _ = select.select([fd], [], [], 0.2)
                if fd in r:
                    data = os.read(fd, 64)
                    if len(data) >= 10 and data[0] == REPORT_ID and data[1] == 0x04:
                        voltage = data[8] << 8 | data[9]
                        
                        # Charging status is reported in data[7] (1 = charging, 0 = discharging)
                        charging = (data[7] == 1)
                        
                        # Charging artificially inflates the terminal voltage by roughly 85mV.
                        # We subtract this offset so the percentage doesn't suddenly drop when unplugged.
                        if charging:
                            voltage = max(0, voltage - 85)
                        
                        # Smooth 1-by-1 percentage curve based on LiPo voltage mapping
                        curve = [
                            (4150, 100), (4100, 90), (4050, 80), (3980, 70),
                            (3870, 60), (3780, 50), (3700, 40), (3650, 30),
                            (3610, 20), (3590, 15), (3550, 10), (3500, 5), (3400, 0)
                        ]
                        
                        if voltage >= curve[0][0]:
                            pct = 100
                        elif voltage <= curve[-1][0]:
                            pct = 0
                        else:
                            for i in range(len(curve)-1):
                                v1, p1 = curve[i]
                                v2, p2 = curve[i+1]
                                if v2 < voltage <= v1:
                                    pct = int(p2 + (voltage - v2) * (p1 - p2) / (v1 - v2))
                                    break
                                    
                        # Clamp percentage just in case
                        if pct is not None:
                            pct = max(0, min(100, pct))
                        
                if pct is not None:
                    return (pct, charging, voltage)
            finally:
                os.close(fd)
        except Exception:
            continue
    return None

def main():
    print("Starting LAMZU battery monitor daemon with exact true percentage (data[6])...")
    
    uhid_fd = None
    device_created = False
    
    last_pct = None
    last_charging = False
    last_voltage = 0
    
    disconnect_timeout = 86400 # 24 hours (don't hide when sleeping/charging)
    last_success_time = time.time()
    
    while True:
        res = read_battery_from_hidraw(last_pct, last_voltage)
        
        if res is not None:
            pct, charging, voltage = res
            last_success_time = time.time()
            
            if not device_created:
                try:
                    if uhid_fd is not None:
                        try:
                            os.close(uhid_fd)
                        except Exception: pass
                    uhid_fd = os.open(UHID_DEVICE, os.O_RDWR | os.O_NONBLOCK)
                    create_uhid_device(uhid_fd, "LAMZU Mouse", HID_RDESC)
                    device_created = True
                    print("Mouse reconnected! Created virtual battery device.")
                except Exception as e:
                    print(f"Failed to create {UHID_DEVICE}: {e}")
                    time.sleep(5)
                    continue
            
            if pct != last_pct or charging != last_charging or voltage != last_voltage:
                print(f"Battery updated: {pct}% (Voltage: {voltage}mV, Charging: {charging})")
                last_pct = pct
                last_charging = charging
                last_voltage = voltage
                if device_created and pct is not None:
                    try:
                        send_battery_input(uhid_fd, pct, charging)
                    except Exception as e:
                        print(f"Failed to send input: {e}")
        else:
            if device_created and (time.time() - last_success_time > disconnect_timeout):
                print(f"Mouse disconnected for {disconnect_timeout}s! Hiding battery device...")
                try:
                    destroy_uhid_device(uhid_fd)
                except Exception:
                    pass
                try:
                    if uhid_fd is not None:
                        os.close(uhid_fd)
                except Exception:
                    pass
                uhid_fd = None
                device_created = False
        
        poll_end = time.time() + 5.0
        while time.time() < poll_end:
            if device_created and uhid_fd is not None:
                r, _, _ = select.select([uhid_fd], [], [], max(0, poll_end - time.time()))
                if uhid_fd in r:
                    try:
                        ev = os.read(uhid_fd, 4380)
                        if len(ev) == 0:
                            # EOF - device closed or broken
                            break
                        if len(ev) >= 4:
                            ev_type = struct.unpack("<I", ev[:4])[0]
                            if ev_type == UHID_GET_REPORT:
                                req_id = struct.unpack("<I", ev[4:8])[0]
                                if last_pct is not None:
                                    send_get_report_reply(uhid_fd, req_id, last_pct, last_charging)
                    except Exception:
                        break
                else:
                    break
            else:
                time.sleep(max(0, poll_end - time.time()))
                break

if __name__ == '__main__':
    main()
