
import os
from functools import wraps

import requests
from flask import Flask, jsonify, request

# ============================================================
# CONFIGURATION
# ============================================================

app = Flask(__name__)

BRIDGE_URL = os.getenv(
    "EMS_BRIDGE_URL",
    "http://127.0.0.1:5000"
).rstrip("/")

SIM_KEY = os.getenv("EMS_SIM_KEY", "")

REQUEST_TIMEOUT = float(
    os.getenv("EMS_GATEWAY_TIMEOUT", "5")
)


# ============================================================
# AUTHENTICATION
# ============================================================

def simulation_auth_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not SIM_KEY:
            return jsonify({
                "ok": False,
                "error": "EMS_SIM_KEY is not configured"
            }), 503

        supplied_key = request.headers.get(
            "X-EMS-SIM-KEY", ""
        )

        if supplied_key != SIM_KEY:
            return jsonify({
                "ok": False,
                "error": "Invalid simulation key"
            }), 401

        return function(*args, **kwargs)

    return wrapper


# ============================================================
# BRIDGE REQUEST HELPER
# ============================================================

def forward_request(method, endpoint, payload=None):
    headers = {}

    if SIM_KEY:
        headers["X-EMS-SIM-KEY"] = SIM_KEY

    try:
        response = requests.request(
            method=method,
            url=f"{BRIDGE_URL}{endpoint}",
            json=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )

        try:
            result = response.json()
        except ValueError:
            result = {
                "ok": False,
                "error": "Bridge returned an invalid response"
            }

        return jsonify(result), response.status_code

    except requests.RequestException as error:
        return jsonify({
            "ok": False,
            "error": "Cannot connect to the main EMS bridge",
            "details": str(error)
        }), 502


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def home():
    return jsonify({
        "ok": True,
        "service": "Carbon-Aware EMS Telemetry Gateway"
    })


@app.get("/api/health")
def health():
    return forward_request("GET", "/api/health")


# ============================================================
# SIMULATION SETTINGS
# ============================================================

@app.get("/api/simsettings")
@simulation_auth_required
def simulation_settings():
    return forward_request("GET", "/api/simsettings")


# ============================================================
# SIMULATION TELEMETRY
# ============================================================

@app.post("/api/simdata")
@simulation_auth_required
def simulation_data():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "ok": False,
            "error": "Expected a JSON object"
        }), 400

    return forward_request(
        "POST",
        "/api/simdata",
        payload
    )


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    print("=" * 55)
    print("       EMS TELEMETRY GATEWAY")
    print("=" * 55)
    print(f"Gateway: {BRIDGE_URL}")
    print("Simulation key configured:", bool(SIM_KEY))
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False,
        threaded=True
    )
