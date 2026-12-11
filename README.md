# AIRVALENT for Home Assistant (ESPHome)

[Deutsche Anleitung](README.de.md)

Read the **AIRVALENT** CO₂ / temperature / humidity monitor (Aspired SIA) in Home Assistant with a cheap ESP32 running ESPHome. Tested with the **M5Stack ATOM Lite**.

The AIRVALENT has no official integration. It does not broadcast its values, and it only allows reading after **Bluetooth pairing with a PIN**, so a plain ESPHome Bluetooth proxy is not enough. This project pairs the ESP32 once and then reads the values every 10 minutes.

You get in Home Assistant: **CO₂, temperature, humidity, air pressure** (not shown on the device display) and **battery**.

> Not affiliated with or endorsed by Aspired SIA. The protocol was reverse engineered ([docs/PROTOCOL.md](docs/PROTOCOL.md)). The firmware only reads; it never writes settings to the AIRVALENT.

## How it works

* One ESP32 per AIRVALENT, placed **close to it** (see [Placement](#placement)).
* You enter the name printed on the bottom of the AIRVALENT (e.g. `AA-XX-YY`) in Home Assistant. The ESP32 finds the device and remembers its MAC address. No MAC in the YAML, the same configuration works for every unit.
* Pairing once with the PIN from the AIRVALENT display, directly from the Home Assistant device page. The bond is stored on the ESP32.
* No permanent connection: every 10 minutes connect, read, disconnect. This saves the AIRVALENT battery and keeps the phone app usable (the AIRVALENT accepts several bonds).

## Requirements

* AIRVALENT monitor (tested: firmware `1.42-20240913`)
* ESP32 with Bluetooth, e.g. M5Stack ATOM Lite (ESP32-PICO-D4)
* Home Assistant with the ESPHome integration
* ESPHome Device Builder (Home Assistant add-on/app, or the container in [docker/](docker/docker-compose.esphome.yml)), tested with ESPHome 2026.11.2
* Wi-Fi at the ESP32 location

## Installation

1. **Copy the package** `esphome/airvalent-common.yaml` into your ESPHome configuration folder (next to the device YAML files). With the Home Assistant add-on this is `/config/esphome/`; the Device Builder does not show package files, use a file editor or Samba.
2. **Secrets:** add `wifi_ssid` and `wifi_password` to your ESPHome secrets (see `esphome/secrets.example.yaml`).
3. **New device in the Device Builder:** "New device", choose a name (e.g. `airvalent-office`), board **M5Stack ATOM Lite**. The builder generates an API key and a fallback hotspot password.
4. **Replace the device YAML** with `esphome/airvalent-office.yaml`. Keep `name`/`friendly_name` and paste the generated API key and hotspot password.
5. **First install via USB.** If "Install" via USB does not work because the builder runs on plain `http://`, use *Install > Manual download > Factory format* and flash the file with [web.esphome.io](https://web.esphome.io) in Chrome or Edge. Later updates go over Wi-Fi.
6. **Add the device in Home Assistant** (discovered automatically, enter the API key) and assign it to the room.

### Pairing

On the device page of the ESP32 in Home Assistant:

1. **Name:** enter the name from the bottom of the AIRVALENT, e.g. `AA-XX-YY`. After a few seconds **MAC** shows the address that was found.
2. Close the AIRVALENT phone app.
3. Press **Pair**. The AIRVALENT shows a 6-digit PIN on its display.
4. Type the PIN into the **PIN** field and press Enter. You have about **30 seconds**.
5. A few seconds later CO₂, temperature, humidity, pressure and battery appear.

Pair only with **Pair**. **Read now** disconnects after 8 seconds, even while the PIN is displayed.

### Clean entity IDs

Home Assistant prefixes entity IDs with the area and the device name, which can lead to IDs like `sensor.office_airvalent_office_co2`. Recommended: rename the device in Home Assistant to `Airvalent`, then *Settings > Entities*, filter for the device, select all, *⋮ > Recreate entity IDs*. Result: `sensor.office_airvalent_co2`, `sensor.office_airvalent_temperature`, … Renaming alone does not change the IDs.

## Entities

| Entity | Description |
|---|---|
| `CO2` | ppm |
| `Temperature` | °C, 0.1 resolution |
| `Humidity` | %, sensor steps of about 0.9 % |
| `Pressure` | hPa |
| `Battery` | % (diagnostic) |
| `Name` | name of the AIRVALENT to read (config) |
| `PIN` | PIN entry for pairing (config) |
| `Pair` | keeps the connection open for 90 s for pairing (config) |
| `Read now` | read immediately (diagnostic) |
| `Connected` | BLE connection active (diagnostic) |
| `MAC` | address found for the name (diagnostic) |
| `Bluetooth signal` | dBm to the AIRVALENT, measured at each reading (diagnostic) |
| `Wi-Fi signal` | dBm (diagnostic) |

Values are kept between readings. If the ESP32 cannot reach the AIRVALENT, the last value stays; use `last_reported` to detect stale data (example in [homeassistant/dashboard_card.yaml](homeassistant/dashboard_card.yaml)). Temperature and humidity are floats (e.g. `20.7999992`), use `| round(1)` in templates.

## Home Assistant examples

* [homeassistant/blueprints/co2_ventilate.yaml](homeassistant/blueprints/co2_ventilate.yaml): blueprint "CO₂ high, ventilate" with optional window contact, quiet time and automatic removal of the notification. Validated with `check_config`; adjust and test with your own notify action.
* [homeassistant/dashboard_card.yaml](homeassistant/dashboard_card.yaml): gauge, tiles and a "no data" warning.

## Analysis tool

[tools/airvalent_ble.py](tools/airvalent_ble.py) (Python, `pip install bleak`) runs on a PC with Bluetooth: find devices (`scan`), dump the GATT structure (`gatt`), log decoded measurements (`measure`). Helpful to check a new AIRVALENT firmware against the protocol.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| MAC stays "searching" | Name misspelled, AIRVALENT out of range, or phone app connected. Place the ESP32 closer for the first test. |
| Readings missing now and then, connecting takes several seconds in the log | Weak Bluetooth link, check `Bluetooth signal` and move the ESP32 closer. |
| Pairing fails, connection drops after about 30 s | PIN not entered in time. Press **Pair** again. |
| PIN shown, but values do not arrive | Paired with **Read now** instead of **Pair**. Repeat with **Pair**. |
| `Error reading char ... status=5` in the log right after connecting | Normal: the first automatic read happens before encryption. |
| Values stop updating, no "unavailable" | AIRVALENT unreachable; check range and the `last_reported` warning. Since 1.0.1 a failed connection no longer blocks further readings; update the package if you use 1.0.0. |
| After switching to the package, odd behaviour | Do a clean build in the Device Builder (*⋮ > Clean build files*). |

## Placement

The AIRVALENT transmits weakly. Measured with an M5Stack ATOM Lite: about **-71 dBm at 50 cm** and **-90 dBm at 3.3 m** (same room). Keep the ESP32 within about **1 m** of the AIRVALENT, with line of sight, and check the `Bluetooth signal` entity:

| Bluetooth signal | Rating |
|---|---|
| better than -75 dBm | good |
| -75 to -85 dBm | borderline, single readings may be missed |
| worse than -85 dBm | too weak, move the ESP32 closer |

A good Wi-Fi signal at the same spot says nothing about the Bluetooth link. Raising the ESP32 transmit power does not help much, because the weak direction is AIRVALENT to ESP32.

## Battery

Reading every 10 minutes adds a short connection per interval. Watch the battery level during the first days. Keep the measurement interval in the AIRVALENT app at 10 minutes (or change `interval:` in the package to match your setting); 1 minute drains the battery within days.

## License

[MIT](LICENSE)
