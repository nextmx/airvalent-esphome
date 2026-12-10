# AIRVALENT Bluetooth protocol

Reverse engineered in December 2026 with `tools/airvalent_ble.py` and checked against the CSV export of the official app. Device firmware `1.42-20240913`. Not affiliated with or endorsed by Aspired SIA. Other firmware versions may differ.

## Device

| Item | Value |
|---|---|
| Manufacturer | Aspired SIA (Latvia), Manufacturer Name String `ASPIRED` |
| Bluetooth name | printed on the bottom of the device, pattern `AA-XX-XX` |
| Radio | Silicon Labs EFR32 (Silicon Labs OTA service `1d14d6ee-fd63-4fa1-bfa4-8f47b42119f0` present) |
| Sensors | CO₂ (photoacoustic NDIR), temperature, relative humidity, **air pressure** (pressure is not shown on the display, only in the app export) |

## Advertising

Only the name and the 128-bit service UUID `b81c94a4-6b2b-4d41-9357-0c8229ea02df`. No manufacturer or service data, so **no passive reading** (unlike e.g. Aranet4). A connection is required.

## Security

* Connecting and service discovery work without pairing.
* Every read except the GATT system values returns `Insufficient Authentication` (ATT error 0x05).
* Pairing uses passkey entry: the device shows a 6-digit PIN on its display, the central enters it (LE Secure Connections with MITM, bonding).
* The device stores several bonds. Phone app, a PC and an ESP32 were bonded at the same time during testing.

## Measurement characteristic

Service `b81c94a4-6b2b-4d41-9357-0c8229ea02df`, characteristic **`e8694d30-a155-4fb4-befa-548e64c88965`** (read, notify). One notification per measurement. 8 bytes, interpret as **one 64-bit little-endian integer**, then:

| Bits | Content | Conversion |
|---|---|---|
| 0–14 | CO₂ | ppm |
| 15–24 | temperature | ÷ 10 = °C |
| 25–34 | relative humidity | ÷ 10 = % (sensor steps of about 0.9 %) |
| 35–47 | air pressure | hPa |
| 48–63 | time of the measurement | × 4 = seconds since 00:00 UTC |

Example `9e 84 65 66 f3 1d 30 2a` → 1182 ppm, 20.3 °C, 43.5 %, 958 hPa, 12:00 UTC.

Verified: 28 measurements (intervals 10 and 1 minute) matched the app export exactly in CO₂, temperature, humidity and pressure.

Not verified: negative temperatures (device rated from −10 °C), humidity above 85 %.

Note: bit 15 is the lowest temperature bit. Reading the first two bytes as a 16-bit value therefore shows a "flag" in bit 15 that is not part of the CO₂ value.

## Other characteristics

| UUID | Example | Meaning |
|---|---|---|
| `4baee551-e271-4c74-af17-1cdde92cde1d` | `4d` | **battery in %** (confirmed against the app) |
| `b1c48eea-4f5c-44f7-9797-73e0ce294881` | `58 02` = 600 | measurement interval in seconds (likely) |
| `426d4fa2-50ea-4a8d-b88c-c58b3e78f857` | 56 bytes | 4 bytes start of day (Unix, 00:00 UTC), 4 bytes 0, then 6 records of 8 bytes in the format above (recent history) |
| `03be7bd9-39bd-4f7c-8ebb-966cd32e4666` | 4 bytes | Unix time of the last measurement (likely) |
| `6db2dedc-ba05-4dc9-b7c9-fb521bb8456b` | `1.42-20240913` | firmware version |
| `34aee92b-1f47-45b2-968e-43907a289167` | `style_id_001_v1.11` | display design |

Other characteristics in the services `9a12de33-…`, `b81c94a4-…` and `ef12154e-…` are writable settings or commands with unknown meaning. **Do not write to them.**
