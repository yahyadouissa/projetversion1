from flask import Flask, render_template, jsonify, request
from flask_sock import Sock
from database import engine, SessionLocal, Base
from models import SensorReading
import json
import threading

app  = Flask(__name__)
sock = Sock(app)
Base.metadata.create_all(bind=engine)

# Clients dashboard (navigateur)
dashboard_clients = set()
# Clients ESP32 connectés : { device_id: ws }
esp32_clients = {}
clients_lock  = threading.Lock()


# ── WebSocket : ESP32 → serveur ──────────────────────
@sock.route("/ws/esp32")
def ws_esp32(ws):
    device_id = "unknown"
    try:
        while True:
            raw = ws.receive()
            if raw is None:
                break

            data = json.loads(raw)

            # Message d'identification : {"type": "hello", "device_id": "esp32_01"}
            if data.get("type") == "hello":
                device_id = data.get("device_id", "unknown")
                with clients_lock:
                    esp32_clients[device_id] = ws
                print(f"[WS] ESP32 identifié : {device_id}")
                ws.send(json.dumps({"status": "ok", "msg": f"Bienvenue {device_id}"}))
                continue

            # Message de données : liste de mesures
            # Format attendu :
            # {
            #   "device_id": "esp32_01",
            #   "readings": [
            #     {"sensor": "temperature", "value": 24.5, "unit": "°C"},
            #     {"sensor": "humidity",    "value": 61.2, "unit": "%"}
            #   ]
            # }
            device_id = data.get("device_id", device_id)
            readings  = data.get("readings", [])

            if not readings:
                ws.send(json.dumps({"status": "error", "msg": "readings vide"}))
                continue

            db      = SessionLocal()
            records = []
            try:
                for r in readings:
                    row = SensorReading(
                        device_id = device_id,
                        sensor    = r.get("sensor", "unknown"),
                        value     = float(r["value"]),
                        unit      = r.get("unit", "")
                    )
                    db.add(row)
                db.commit()
                # Recharger pour avoir les IDs et timestamps
                db.expire_all()
                for r in readings:
                    last = (db.query(SensorReading)
                              .filter_by(device_id=device_id, sensor=r.get("sensor"))
                              .order_by(SensorReading.id.desc())
                              .first())
                    if last:
                        records.append(last.to_dict())
            finally:
                db.close()

            print(f"[DB] {device_id} → {len(records)} mesure(s) sauvegardée(s)")

            # Broadcast temps réel vers dashboards
            broadcast = json.dumps({"type": "new_readings", "data": records})
            with clients_lock:
                dead = set()
                for client in dashboard_clients:
                    try:
                        client.send(broadcast)
                    except Exception:
                        dead.add(client)
                dashboard_clients.difference_update(dead)

            ws.send(json.dumps({"status": "ok", "saved": len(records)}))

    except Exception as e:
        print(f"[WS] ESP32 déconnecté ({device_id}) : {e}")
    finally:
        with clients_lock:
            esp32_clients.pop(device_id, None)


# ── WebSocket : dashboard → serveur (temps réel) ─────
@sock.route("/ws/dashboard")
def ws_dashboard(ws):
    with clients_lock:
        dashboard_clients.add(ws)
    try:
        while True:
            ws.receive()
    except Exception:
        pass
    finally:
        with clients_lock:
            dashboard_clients.discard(ws)


# ── HTTP : envoyer une commande vers un ESP32 ─────────
@app.route("/api/command/<device_id>", methods=["POST"])
def send_command(device_id):
    """
    Envoie une commande JSON à un ESP32 connecté.
    Body JSON exemple : {"command": "set_interval", "value": 10}
    """
    with clients_lock:
        ws = esp32_clients.get(device_id)

    if ws is None:
        return jsonify({"status": "error", "msg": f"{device_id} non connecté"}), 404

    payload = request.get_json()
    try:
        ws.send(json.dumps(payload))
        return jsonify({"status": "ok", "sent": payload})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500


# ── HTTP : données ────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/data")
def api_data():
    device_id = request.args.get("device_id")
    sensor    = request.args.get("sensor")
    db = SessionLocal()
    try:
        q = db.query(SensorReading).order_by(SensorReading.timestamp.desc())
        if device_id:
            q = q.filter_by(device_id=device_id)
        if sensor:
            q = q.filter_by(sensor=sensor)
        rows = q.limit(200).all()
        return jsonify([r.to_dict() for r in reversed(rows)])
    finally:
        db.close()
@app.route("/api/data", methods=["POST"])
def receive_data_http():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "msg": "body vide"}), 400

    device_id = data.get("device_id", "test_device")
    readings  = data.get("readings", [])

    if not readings:
        return jsonify({"status": "error", "msg": "readings vide"}), 400

    db = SessionLocal()
    try:
        for r in readings:
            row = SensorReading(
                device_id = device_id,
                sensor    = r.get("sensor", "unknown"),
                value     = float(r["value"]),
                unit      = r.get("unit", "")
            )
            db.add(row)
        db.commit()
    finally:
        db.close()

    return jsonify({"status": "ok", "saved": len(readings)})

@app.route("/api/devices")
def api_devices():
    """Liste les device_id distincts en base."""
    db = SessionLocal()
    try:
        rows = db.query(SensorReading.device_id).distinct().all()
        return jsonify([r[0] for r in rows])
    finally:
        db.close()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)