# Système IoT ESP32 — Flask + WebSocket + SQLite

## Description
Système de monitoring temps réel : ESP32 collecte des données capteurs
et les transmet via WebSocket à un serveur Flask qui les stocke en SQLite
et les affiche sur un dashboard web en temps réel.

## Structure
```
server_flask/
├── app.py
├── database.py
├── models.py
├── requirements.txt
├── templates/index.html
└── arduino/esp32_generic.ino
```

## Installation
```bash
pip install -r requirements.txt
python app.py
```

## Accès
- Dashboard : http://127.0.0.1:8080/
- API données : http://127.0.0.1:8080/api/data
- API devices : http://127.0.0.1:8080/api/devices

## Configuration ESP32
Dans `arduino/esp32_generic.ino`, modifier :
- `SSID` et `PASSWORD`
- `SERVER_IP` avec l'IP du PC

## Bibliothèques Arduino
- WebSockets (Markus Sattler)
- ArduinoJson (Benoit Blanchon)