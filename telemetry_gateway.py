
import os
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

BRIDGE_URL = os.getenv("EMS_BRIDGE_URL", "http://127.0.0.1:5000").rstrip("/")
SIM_KEY = os.getenv("EMS_SIM_KEY", "")
TIMEOUT = float(os.getenv("EMS_GATEWAY_TIMEOUT", "5"))


@app.get("/api/health")
def health():
    try:
        response = requests.get(
            f"{BRIDGE_URL}/api/health",
            timeout=TIMEOUT
        )
        response.raise_for_status()
        return jsonify(response.json())
    except requests.RequestException as exc:
        return jsonify({"ok": False, "error": str(exc)}), 502


@app.get("/api/simsettings")
def simsettings():
    if not SIM_KEY:
        return jsonify({"ok": False, "error": "Simulation key not configured"}), 503

    try:
        response = requests.get(
            f"{BRIDGE_URL}/api/simsettings",
            headers={"X-EMS-SIM-KEY": SIM_KEY},
            timeout=TIMEOUT
        )
        return response.content, response.status_code, {
            "Content-Type": "application/json"
        }
    except requests.RequestException as exc:
        return jsonify({"ok": False, "error": str(exc)}), 502


@app.post("/api/simdata")
def simdata():
    if not SIM_KEY:
        return jsonify({"ok": False, "error": "Simulation key not configured"}), 503

    try:
        response = requests.post(
            f"{BRIDGE_URL}/api/simdata",
            json=request.get_json(silent=True),
            headers={"X-EMS-SIM-KEY": SIM_KEY},
            timeout=TIMEOUT
        )
        return response.content, response.status_code, {
            "Content-Type": "application/json"
        }
    except requests.RequestException as exc:
        return jsonify({"ok": False, "error": str(exc)}), 502


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
