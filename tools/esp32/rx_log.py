#!/usr/bin/env python3
"""Log the twinbus_rx firmware output (ESP32-S3, UART 921600 Bd) to the terminal and a file.

usage: rx_log.py [--port /dev/ttyACM1] [--out captures/esp32/rx_YYYYmmdd_HHMMSS.log] [--raw] [--seconds N]
Keys are sent once at start: --raw sends 'r' (raw durations on).
"""
import argparse, os, sys, time
import serial

ap = argparse.ArgumentParser()
ap.add_argument("--port", default="/dev/ttyACM1")
ap.add_argument("--baud", type=int, default=921600)
ap.add_argument("--out")
ap.add_argument("--raw", action="store_true", help="switch raw duration dump on")
ap.add_argument("--noise", action="store_true", help="also show noise packets")
ap.add_argument("--seconds", type=float, default=0, help="stop after N s (0 = until Ctrl-C)")
a = ap.parse_args()

out = a.out or time.strftime("captures/esp32/rx_%Y%m%d_%H%M%S.log")
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
def connect():
    """open the port (retrying while it is absent) and send the start-up keys"""
    while True:
        try:
            s = serial.Serial()
            s.port, s.baudrate, s.timeout = a.port, a.baud, 0.2
            s.dtr = s.rts = False          # do not reset / enter download mode on open
            s.open()
            break
        except serial.SerialException:
            time.sleep(1)
    time.sleep(0.5)                        # opening the port resets the ESP: wait for boot
    if a.raw:
        s.write(b"r")
    if a.noise:
        s.write(b"n")
    return s

s = connect()
t0 = time.time()
with open(out, "a") as f:
    f.write(f"# {time.strftime('%Y-%m-%d %H:%M:%S')} port {a.port}\n")
    try:
        while not a.seconds or time.time() - t0 < a.seconds:
            try:
                line = s.readline()
            except (serial.SerialException, OSError):
                msg = f"{time.time() - t0:9.3f} # port lost, reconnecting"
                print(msg); f.write(msg + "\n"); f.flush()
                try:
                    s.close()
                except Exception:
                    pass
                s = connect()
                msg = f"{time.time() - t0:9.3f} # reconnected (ESP was reset)"
                print(msg); f.write(msg + "\n"); f.flush()
                continue
            if not line:
                continue
            txt = line.decode(errors="replace").rstrip("\r\n")
            stamp = f"{time.time() - t0:9.3f} "
            f.write(stamp + txt + "\n"); f.flush()
            print(stamp + txt)
    except KeyboardInterrupt:
        pass
print(f"saved {out}", file=sys.stderr)
