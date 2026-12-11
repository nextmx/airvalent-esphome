# Changelog

## 1.0.2 (2026-12-11)

* Fix: the ESP32 could crash (`r_assert` in the Bluetooth controller, `bt.c`) while connecting with a weak signal. Version 1.0.1 started the connection directly while the active scan was still running. The connection now goes through the ESPHome BLE tracker, which stops the scan first and gives Bluetooth priority over Wi-Fi during the connection. **Update recommended.**

## 1.0.1 (2026-12-11)

* Fix: after a failed connection attempt (e.g. weak signal) the ESP32 stopped reading until it was restarted. The blocking `ble_client.connect` / `ble_client.disconnect` actions wait for an event that never arrives in that case. Connecting and disconnecting now use timeouts (30 s / 15 s), and the next interval simply tries again.
* New diagnostic entity `Bluetooth signal` (RSSI to the AIRVALENT, measured at each reading).
* README: placement section with measured signal values (the AIRVALENT transmits weakly, keep the ESP32 within about 1 m).

## 1.0.0 (2026-12-10)

* ESPHome package `airvalent-common.yaml`: AIRVALENT selected by name from Home Assistant, PIN pairing from the device page, read every 10 minutes without a permanent connection, CO₂, temperature, humidity, pressure, battery.
* Protocol documentation (firmware 1.42-20240913).
* Analysis tool `tools/airvalent_ble.py` (scan, GATT dump, decoded measurement log).
* Home Assistant blueprint "CO₂ high, ventilate" and example dashboard cards.
