#!/usr/bin/env python3
"""
airvalent_ble.py | Bluetooth analysis tool for AIRVALENT CO2 monitors

Runs on a PC with Bluetooth (Windows, macOS, Linux/BlueZ). Useful to find
your AIRVALENT, to check a new firmware against docs/PROTOCOL.md, or to log
measurements without the app.

Requirements: Python 3.10+, `pip install bleak`. Close the phone app while
testing (an open app connection suppresses advertising).

Modes:
  scan    Passive. Logs every change of name, manufacturer data, service
          data and service UUIDs (JSON lines).
  gatt    Connects without pairing and dumps services and characteristics.
          --read       also read all readable characteristics
          --notify N   subscribe to all notify/indicate characteristics for N s
  measure Reads and decodes the measurement characteristic and logs every
          notification (CSV). Requires pairing (see below).

Pairing: the AIRVALENT requires BLE pairing with the 6-digit PIN shown on its
display. On Windows: Settings > Bluetooth & devices > Add device > Bluetooth,
select the AIRVALENT, enter the PIN. The device accepts several bonds (phone
app and PC worked in parallel during testing).

Examples:
  python airvalent_ble.py scan --all --duration 30
  python airvalent_ble.py scan --address AA:BB:CC:DD:EE:FF --duration 900
  python airvalent_ble.py gatt --address AA:BB:CC:DD:EE:FF --read --notify 120
  python airvalent_ble.py measure --address AA:BB:CC:DD:EE:FF --duration 1200

macOS: CoreBluetooth reports a per-device UUID instead of the MAC address.
Use that UUID for --address. The real MAC is only visible on Windows/Linux.
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime

try:
    from bleak import BleakClient, BleakScanner
    from bleak.exc import BleakError
except ImportError:
    sys.exit("bleak missing: pip install bleak")

MEASUREMENT_UUID = "e8694d30-a155-4fb4-befa-548e64c88965"


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def file_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def hexstr(data: bytes) -> str:
    return data.hex(" ")


def decode(data: bytes) -> dict:
    """Decode the 8-byte measurement value (64-bit little endian bit fields):
    bits 0-14 CO2 ppm, 15-24 temperature 0.1 degC, 25-34 humidity 0.1 %,
    35-47 pressure hPa, 48-63 time (seconds since 00:00 UTC / 4).
    """
    v = int.from_bytes(data[:8], "little")
    sec = ((v >> 48) & 0xFFFF) * 4
    return {
        "co2": v & 0x7FFF,
        "temperature": ((v >> 15) & 0x3FF) / 10,
        "humidity": ((v >> 25) & 0x3FF) / 10,
        "pressure": (v >> 35) & 0x1FFF,
        "time_utc": f"{sec // 3600:02d}:{sec % 3600 // 60:02d}",
    }


# --------------------------------------------------------------------------
async def scan(args) -> None:
    out = f"airvalent_scan_{file_stamp()}.jsonl"
    last: dict[str, dict] = {}
    names: dict[str, str] = {}

    def matches(address: str, name: str) -> bool:
        if args.address:
            return address.upper() == args.address.upper()
        if args.all:
            return bool(name)
        return args.filter.lower() in name.lower()

    def callback(device, adv) -> None:
        name = adv.local_name or device.name or names.get(device.address, "")
        if name:
            names[device.address] = name
        if not matches(device.address, name):
            return
        state = {
            "name": name,
            "manufacturer_data": {f"0x{c:04X}": hexstr(d) for c, d in adv.manufacturer_data.items()},
            "service_data": {u: hexstr(d) for u, d in adv.service_data.items()},
            "service_uuids": sorted(adv.service_uuids),
            "tx_power": adv.tx_power,
        }
        if last.get(device.address) == state:
            return
        last[device.address] = state
        entry = {"time": now_iso(), "address": device.address, "rssi": adv.rssi, **state}
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"\n[{entry['time']}] {device.address}  {name}  RSSI {adv.rssi} dBm")
        for c, d in entry["manufacturer_data"].items():
            print(f"  manufacturer {c}: {d}")
        for u, d in entry["service_data"].items():
            print(f"  service data {u}: {d}")
        if entry["service_uuids"]:
            print(f"  service UUIDs: {', '.join(entry['service_uuids'])}")

    print(f"Scanning {args.duration} s, log: {out} (changes only, Ctrl+C to stop)")
    async with BleakScanner(detection_callback=callback, scanning_mode="active"):
        await asyncio.sleep(args.duration)
    print(f"\nDone. Devices with changes: {len(last)}")


# --------------------------------------------------------------------------
async def gatt(args) -> None:
    out = f"airvalent_gatt_{file_stamp()}.json"
    result = {"time": now_iso(), "address": args.address, "services": [], "notifications": []}

    device = await BleakScanner.find_device_by_address(args.address, timeout=20)
    if device is None:
        sys.exit("Device not found. Phone app closed? Address correct?")

    async with BleakClient(device, timeout=30) as client:
        print(f"Connected to {device.name or '?'} ({args.address}), MTU {client.mtu_size}")
        for service in client.services:
            s = {"uuid": service.uuid, "description": service.description,
                 "handle": service.handle, "characteristics": []}
            print(f"\nService {service.uuid} ({service.description})")
            for char in service.characteristics:
                c = {"uuid": char.uuid, "handle": char.handle, "description": char.description,
                     "properties": list(char.properties),
                     "descriptors": [{"uuid": d.uuid, "handle": d.handle} for d in char.descriptors]}
                print(f"  Char {char.uuid}  handle {char.handle}  [{', '.join(char.properties)}]")
                if args.read and "read" in char.properties:
                    try:
                        value = await client.read_gatt_char(char)
                        c["value_hex"] = hexstr(value)
                        c["value_text"] = value.decode("utf-8", errors="replace")
                        print(f"    value: {c['value_hex']}  |{c['value_text']}|")
                    except (BleakError, OSError) as e:
                        # "Insufficient Authentication" means pairing is required
                        c["read_error"] = str(e)
                        print(f"    read error: {e}")
                s["characteristics"].append(c)
            result["services"].append(s)

        if args.notify > 0:
            def handler(char, data: bytearray) -> None:
                e = {"time": now_iso(), "uuid": char.uuid, "hex": hexstr(bytes(data))}
                result["notifications"].append(e)
                print(f"[{e['time']}] notify {char.uuid}: {e['hex']}")

            for service in client.services:
                for char in service.characteristics:
                    if {"notify", "indicate"} & set(char.properties):
                        try:
                            await client.start_notify(char, handler)
                        except (BleakError, OSError) as e:
                            result.setdefault("subscribe_errors", {})[char.uuid] = str(e)
                            print(f"subscribe {char.uuid} failed: {e}")
            print(f"\nWaiting {args.notify} s for notifications ...")
            await asyncio.sleep(args.notify)

    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nSaved: {out}")


# --------------------------------------------------------------------------
async def measure(args) -> None:
    out = f"airvalent_measure_{file_stamp()}.csv"
    with open(out, "w", encoding="utf-8") as f:
        f.write("time_pc;time_device_utc;co2_ppm;temperature_c;humidity_pct;pressure_hpa;raw\n")

    def log(data: bytes, source: str) -> None:
        w = decode(data)
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"{now_iso()};{w['time_utc']};{w['co2']};{w['temperature']};"
                    f"{w['humidity']};{w['pressure']};{hexstr(data)}\n")
        print(f"[{datetime.now():%H:%M:%S}] {source:6} {w['time_utc']} UTC  CO2 {w['co2']:5d} ppm  "
              f"{w['temperature']:5.1f} C  {w['humidity']:5.1f} %  {w['pressure']:4d} hPa")

    device = await BleakScanner.find_device_by_address(args.address, timeout=20)
    if device is None:
        sys.exit("Device not found.")
    async with BleakClient(device, timeout=30) as client:
        print(f"Connected. Log: {out}\n")
        log(bytes(await client.read_gatt_char(MEASUREMENT_UUID)), "read")
        await client.start_notify(MEASUREMENT_UUID, lambda c, d: log(bytes(d), "notify"))
        await asyncio.sleep(args.duration)
    print(f"\nDone. Log: {out}")


# --------------------------------------------------------------------------
def main() -> None:
    p = argparse.ArgumentParser(description="Bluetooth analysis for AIRVALENT CO2 monitors")
    sub = p.add_subparsers(dest="mode", required=True)

    ps = sub.add_parser("scan", help="log advertising passively")
    ps.add_argument("--duration", type=int, default=60, help="seconds (default 60)")
    g = ps.add_mutually_exclusive_group()
    g.add_argument("--filter", default="AA-", help="part of the name (default: AA-)")
    g.add_argument("--address", help="only this address")
    g.add_argument("--all", action="store_true", help="all devices with a name")

    pg = sub.add_parser("gatt", help="dump the GATT structure")
    pg.add_argument("--address", required=True)
    pg.add_argument("--read", action="store_true", help="read readable characteristics")
    pg.add_argument("--notify", type=int, default=0, help="seconds to record notifications")

    pm = sub.add_parser("measure", help="log decoded measurements (pairing required)")
    pm.add_argument("--address", required=True)
    pm.add_argument("--duration", type=int, default=900, help="seconds (default 900)")

    args = p.parse_args()
    modes = {"scan": scan, "gatt": gatt, "measure": measure}
    try:
        asyncio.run(modes[args.mode](args))
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
