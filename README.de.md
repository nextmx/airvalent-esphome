# AIRVALENT für Home Assistant (ESPHome)

[English version](README.md)

Liest den CO₂-, Temperatur- und Feuchtemonitor **AIRVALENT** (Aspired SIA) mit einem günstigen ESP32 und ESPHome in Home Assistant aus. Getestet mit dem **M5Stack ATOM Lite**.

Für den AIRVALENT gibt es keine offizielle Integration. Er sendet seine Werte nicht im Advertising und lässt das Lesen erst nach einer **Bluetooth-Kopplung mit PIN** zu. Ein normaler ESPHome-Bluetooth-Proxy reicht deshalb nicht. Dieses Projekt koppelt den ESP32 einmal und liest danach alle 10 Minuten.

In Home Assistant stehen dann **CO₂, Temperatur, Luftfeuchtigkeit, Luftdruck** (am Display nicht sichtbar) und **Batterie** zur Verfügung.

> Kein offizielles Projekt von Aspired SIA. Das Protokoll wurde selbst entschlüsselt ([docs/PROTOCOL.md](docs/PROTOCOL.md), englisch). Die Firmware liest nur und schreibt keine Einstellungen auf den AIRVALENT.

## Funktionsweise

* Ein ESP32 je AIRVALENT, **nah am Gerät** (siehe [Aufstellung](#aufstellung)).
* In Home Assistant trägst du den Namen von der Unterseite des AIRVALENT ein (z.B. `AA-XX-YY`). Der ESP32 sucht das Gerät und merkt sich die MAC-Adresse. Keine MAC in der YAML-Datei, dieselbe Konfiguration passt für jedes Gerät.
* Einmalige Kopplung mit dem PIN vom Display, direkt über die Geräteseite in Home Assistant. Die Kopplung bleibt im ESP32 gespeichert.
* Keine Dauerverbindung: alle 10 Minuten verbinden, lesen, trennen. Das schont die Batterie des AIRVALENT, und die Handy-App bleibt nutzbar (der AIRVALENT speichert mehrere Kopplungen).

## Voraussetzungen

* AIRVALENT (getestet: Firmware `1.42-20240913`)
* ESP32 mit Bluetooth, z.B. M5Stack ATOM Lite (ESP32-PICO-D4)
* Home Assistant mit der ESPHome-Integration
* ESPHome Device Builder (Add-on/App in Home Assistant oder als Container, siehe [docker/](docker/docker-compose.esphome.yml)), getestet mit ESPHome 2026.11.2
* WLAN am Standort des ESP32

## Einrichtung

1. **Paket kopieren:** `esphome/airvalent-common.yaml` in den ESPHome-Konfigurationsordner legen, neben die Gerätedateien. Beim Add-on ist das `/config/esphome/`. Der Device Builder zeigt Paketdateien nicht an, also per Datei-Editor, Samba oder File Station.
2. **Secrets:** `wifi_ssid` und `wifi_password` in die ESPHome-Secrets eintragen (Vorlage `esphome/secrets.example.yaml`).
3. **Neues Gerät im Device Builder:** „Neues Gerät“, Name wählen (z.B. `airvalent-buero`), Board **M5Stack ATOM Lite**. Der Builder erzeugt einen API-Schlüssel und ein Hotspot-Passwort.
4. **Gerätedatei ersetzen** durch `esphome/airvalent-office.yaml`. `name`/`friendly_name` anpassen, den erzeugten API-Schlüssel und das Hotspot-Passwort übernehmen.
5. **Erstes Flashen per USB.** Klappt „Installieren“ per USB nicht, weil der Builder über `http://` läuft: *Installieren > Manual download > Factory format* und die Datei in Chrome oder Edge über [web.esphome.io](https://web.esphome.io) aufspielen. Spätere Updates gehen per WLAN.
6. **In Home Assistant hinzufügen** (wird automatisch gefunden, API-Schlüssel eingeben) und dem Raum zuordnen.

### Koppeln

Auf der Geräteseite des ESP32 in Home Assistant:

1. **Name:** Namen von der Unterseite des AIRVALENT eintragen, z.B. `AA-XX-YY`. Nach einigen Sekunden steht unter **MAC** die gefundene Adresse.
2. Die AIRVALENT-App am Handy schliessen.
3. **Pair** drücken. Der AIRVALENT zeigt einen 6-stelligen PIN auf dem Display.
4. Den PIN ins Feld **PIN** tippen, Enter. Dafür bleiben etwa **30 Sekunden**.
5. Kurz danach erscheinen CO₂, Temperatur, Feuchte, Luftdruck und Batterie.

Nur mit **Pair** koppeln. **Read now** trennt nach 8 Sekunden, auch wenn der PIN gerade angezeigt wird.

Die Entitätsnamen sind englisch. In Home Assistant kannst du sie bei Bedarf umbenennen.

### Saubere Entitäts-IDs

Home Assistant setzt Bereich und Gerätename vor die ID, daraus wird schnell `sensor.buero_airvalent_buero_co2`. Empfehlung: das Gerät in Home Assistant in `Airvalent` umbenennen, dann *Einstellungen > Entitäten*, nach dem Gerät filtern, alle markieren, *⋮ > Entitäts-IDs neu erstellen*. Ergebnis: `sensor.buero_airvalent_co2`, `sensor.buero_airvalent_temperature` usw. Umbenennen allein ändert die IDs nicht.

## Entitäten

| Entität | Bedeutung |
|---|---|
| `CO2` | ppm |
| `Temperature` | °C, Auflösung 0,1 |
| `Humidity` | %, Sensor liefert Stufen von etwa 0,9 % |
| `Pressure` | hPa |
| `Battery` | % (Diagnose) |
| `Name` | Name des AIRVALENT, der gelesen wird (Konfiguration) |
| `PIN` | PIN-Eingabe für die Kopplung (Konfiguration) |
| `Pair` | hält die Verbindung 90 s zum Koppeln (Konfiguration) |
| `Read now` | sofort lesen (Diagnose) |
| `Connected` | Bluetooth-Verbindung aktiv (Diagnose) |
| `MAC` | zum Namen gefundene Adresse (Diagnose) |
| `Bluetooth signal` | dBm zum AIRVALENT, bei jedem Lesen gemessen (Diagnose) |
| `Wi-Fi signal` | dBm (Diagnose) |

Die Werte bleiben zwischen den Messungen stehen. Erreicht der ESP32 den AIRVALENT nicht, bleibt der letzte Wert; veraltete Werte erkennst du über `last_reported` (Beispiel in [homeassistant/dashboard_card.yaml](homeassistant/dashboard_card.yaml)). Temperatur und Feuchte sind Gleitkommazahlen (z.B. `20.7999992`), in Vorlagen `| round(1)` verwenden.

## Beispiele für Home Assistant

* [homeassistant/blueprints/co2_ventilate.yaml](homeassistant/blueprints/co2_ventilate.yaml): Blueprint „CO₂ high, ventilate“ mit optionalem Fensterkontakt, Ruhezeit und automatischem Entfernen der Meldung. Mit `check_config` geprüft; mit deiner eigenen Benachrichtigung testen.
* [homeassistant/dashboard_card.yaml](homeassistant/dashboard_card.yaml): Anzeige, Kacheln und Warnung „keine Daten“.

## Analyse-Werkzeug

[tools/airvalent_ble.py](tools/airvalent_ble.py) (Python, `pip install bleak`) läuft auf einem PC mit Bluetooth: Geräte finden (`scan`), GATT-Struktur auslesen (`gatt`), Messwerte dekodiert mitschreiben (`measure`). Nützlich, um eine neue AIRVALENT-Firmware gegen das Protokoll zu prüfen.

## Fehlersuche

| Symptom | Ursache / Lösung |
|---|---|
| MAC bleibt auf „searching“ | Name falsch geschrieben, AIRVALENT ausser Reichweite oder App verbunden. ESP32 für den ersten Test näher stellen. |
| Einzelne Messungen fehlen, Verbindungsaufbau dauert im Log mehrere Sekunden | Schwache Bluetooth-Verbindung, `Bluetooth signal` prüfen und ESP32 näher stellen. |
| Kopplung scheitert, Verbindung bricht nach etwa 30 s ab | PIN nicht rechtzeitig eingegeben. **Pair** erneut drücken. |
| PIN angezeigt, aber keine Werte | Mit **Read now** statt **Pair** gekoppelt. Mit **Pair** wiederholen. |
| `Error reading char ... status=5` im Log direkt nach dem Verbinden | Normal: das erste automatische Lesen kommt vor der Verschlüsselung. |
| Werte ändern sich nicht mehr, aber nicht „nicht verfügbar“ | AIRVALENT nicht erreichbar; Reichweite und `last_reported`-Warnung prüfen. Seit 1.0.1 blockiert ein fehlgeschlagener Verbindungsaufbau das Lesen nicht mehr; bei Version 1.0.0 das Paket aktualisieren. |
| Seltsames Verhalten nach Umstellung auf das Paket | Im Device Builder neu kompilieren (*⋮ > Clean build files*). |

## Aufstellung

Der AIRVALENT sendet schwach. Gemessen mit einem M5Stack ATOM Lite: etwa **-71 dBm auf 50 cm** und **-90 dBm auf 3,3 m** (im selben Raum). Den ESP32 deshalb höchstens etwa **1 m** vom AIRVALENT entfernt aufstellen, mit Sichtverbindung, und den Wert `Bluetooth signal` prüfen:

| Bluetooth-Signal | Bewertung |
|---|---|
| besser als -75 dBm | gut |
| -75 bis -85 dBm | grenzwertig, einzelne Messungen können fehlen |
| schlechter als -85 dBm | zu schwach, ESP32 näher stellen |

Gutes WLAN am selben Platz sagt nichts über die Bluetooth-Verbindung aus. Mehr Sendeleistung am ESP32 hilft kaum, denn die schwache Richtung ist AIRVALENT zum ESP32.

## Batterie

Das Lesen alle 10 Minuten kostet je Intervall eine kurze Verbindung. In den ersten Tagen den Batteriestand beobachten. Das Messintervall in der AIRVALENT-App auf 10 Minuten lassen (oder `interval:` im Paket anpassen); 1 Minute leert die Batterie innerhalb weniger Tage.

## Lizenz

[MIT](LICENSE)
