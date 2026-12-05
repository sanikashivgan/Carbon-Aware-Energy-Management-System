
import os
import secrets
import threading
from datetime import datetime, timezone
from functools import wraps

import requests
from flask import Flask, jsonify, request, send_from_directory

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")

app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")

app.config["JSON_SORT_KEYS"] = False

DASHBOARD_USER = os.getenv("EMS_DASHBOARD_USER", "")
DASHBOARD_PASSWORD = os.getenv("EMS_DASHBOARD_PASSWORD", "")
SIM_KEY = os.getenv("EMS_SIM_KEY", "")

ESP32_URL = os.getenv("EMS_ESP32_URL", "").rstrip("/")
ESP32_TIMEOUT = float(os.getenv("EMS_ESP32_TIMEOUT", "2"))

DEFAULT_GRID_FACTOR = 700.0
DEFAULT_TARIFF = 8.0

lock = threading.RLock()

# In-memory dashboard sessions. Restarting the server clears sessions.
sessions = set()

# ============================================================
# APPLICATION STATE
# ============================================================

state = {
    "authenticated": False,
    "source": "unknown",
    "simulation": False,
    "mode": "NORMAL",

    "fan_on": False,
    "motor_on": False,

    "fan_voltage": 0.0,
    "fan_current": 0.0,
    "fan_power": 0.0,

    "motor_voltage": 0.0,
    "motor_current": 0.0,
    "motor_power": 0.0,

    "total_power": 0.0,
    "energy_kwh": 0.0,
    "carbon_g": 0.0,
    "cost_inr": 0.0,

    "temperature_c": None,
    "humidity_percent": None,

    "grid_factor_g_per_kwh": DEFAULT_GRID_FACTOR,
    "tariff_per_kwh": DEFAULT_TARIFF,
    "carbon_threshold": 500.0,

    "last_update": None,
    "last_error": None,
    "esp32_connected": False,
    "hardware_confirmed": False,
}

# ============================================================
# HELPERS
# ============================================================

def safe_float(value, default=0.0):
    try:
        number = float(value)
        if number != number or number in (float("inf"), float("-inf")):
            return default
        return number
    except (TypeError, ValueError):
        return default


def safe_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        value = value.strip().lower()
        if value in ("true", "1", "on", "yes"):
            return True
        if value in ("false", "0", "off", "no"):
            return False
    return default


def json_error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return ""


def dashboard_auth_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        token = get_bearer_token()
        if not token or token not in sessions:
            return json_error("Authentication required", 401)
        return function(*args, **kwargs)
    return wrapper


def simulation_auth_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not SIM_KEY:
            return json_error("EMS_SIM_KEY is not configured on the server", 503)

        supplied_key = request.headers.get("X-EMS-SIM-KEY", "")
        if not secrets.compare_digest(supplied_key, SIM_KEY):
            return json_error("Invalid simulation key", 401)

        return function(*args, **kwargs)
    return wrapper


def calculate_totals():
    state["total_power"] = (
        state["fan_power"] + state["motor_power"]
    )

    state["carbon_g"] = (
        state["energy_kwh"] * state["grid_factor_g_per_kwh"]
    )

    state["cost_inr"] = (
        state["energy_kwh"] * state["tariff_per_kwh"]
    )


def snapshot():
    with lock:
        calculate_totals()

        fan = {
            "on": state["fan_on"],
            "voltage_V": state["fan_voltage"],
            "current_mA": state["fan_current"],
            "power_W": state["fan_power"],
            "valid": state["source"] in ("simulation", "hardware"),
        }

        motor = {
            "on": state["motor_on"],
            "voltage_V": state["motor_voltage"],
            "current_mA": state["motor_current"],
            "power_W": state["motor_power"],
            "valid": state["source"] in ("simulation", "hardware"),
        }

        return {
            "ok": True,
            "authenticated": True,
            "source": state["source"],
            "simulation": state["simulation"],
            "mode": state["mode"],

            "fan_on": state["fan_on"],
            "motor_on": state["motor_on"],

            "fan_voltage": state["fan_voltage"],
            "fan_current": state["fan_current"],
            "fan_power": state["fan_power"],

            "motor_voltage": state["motor_voltage"],
            "motor_current": state["motor_current"],
            "motor_power": state["motor_power"],

            "voltage_V": state["fan_voltage"] + state["motor_voltage"],
            "current_A": (
                state["fan_current"] + state["motor_current"]
            ) / 1000.0,
            "power_W": state["total_power"],
            "energy_kWh": state["energy_kwh"],
            "carbon_g": state["carbon_g"],
            "cost_inr": state["cost_inr"],

            "ina1": fan,
            "ina2": motor,

            "temperature_C": state["temperature_c"],
            "humidity_percent": state["humidity_percent"],

            "gridFactor_g_per_kWh": state["grid_factor_g_per_kwh"],
            "tariff_per_kWh": state["tariff_per_kwh"],
            "carbonThreshold": state["carbon_threshold"],

            "last_update": state["last_update"],
            "last_error": state["last_error"],
            "esp32_connected": state["esp32_connected"],
            "hardware_confirmed": state["hardware_confirmed"],
        }


def update_timestamp():
    state["last_update"] = datetime.now(timezone.utc).isoformat()


def send_esp32_control(fan_on, motor_on):
    """
    Sends a command only when EMS_ESP32_URL is configured.

    The ESP32 must expose POST /api/control and accept:
        {"fan_on": true, "motor_on": false}

    A successful HTTP response alone does not prove that the
    physical relay or load has switched.
    """
    if not ESP32_URL:
        state["esp32_connected"] = False
        state["hardware_confirmed"] = False
        return False, "ESP32 URL is not configured"

    try:
        response = requests.post(
            ESP32_URL + "/api/control",
            json={
                "fan_on": bool(fan_on),
                "motor_on": bool(motor_on),
            },
            timeout=ESP32_TIMEOUT,
        )
        response.raise_for_status()

        state["esp32_connected"] = True
        state["hardware_confirmed"] = False
        return True, "Command sent; physical relay state not verified"

    except requests.RequestException as exc:
        state["esp32_connected"] = False
        state["hardware_confirmed"] = False
        state["last_error"] = str(exc)
        return False, str(exc)


# ============================================================
# WEB PAGES
# ============================================================

@app.get("/")
def home():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "ok": True,
        "service": "Carbon-Aware EMS Bridge",
        "time": datetime.now(timezone.utc).isoformat(),
    })


# ============================================================
# DASHBOARD LOGIN / LOGOUT
# ============================================================

@app.post("/api/login")
def login():
    if not DASHBOARD_USER or not DASHBOARD_PASSWORD:
        return json_error(
            "Dashboard credentials are not configured on the server",
            503,
        )

    data = request.get_json(silent=True) or {}

    username = str(data.get("username", ""))
    password = str(data.get("password", ""))

    user_ok = secrets.compare_digest(username, DASHBOARD_USER)
    password_ok = secrets.compare_digest(password, DASHBOARD_PASSWORD)

    if not (user_ok and password_ok):
        return json_error("Invalid username or password", 401)

    token = secrets.token_urlsafe(32)

    with lock:
        sessions.add(token)

    return jsonify({
        "ok": True,
        "authenticated": True,
        "token": token,
    })


@app.post("/api/logout")
@dashboard_auth_required
def logout():
    token = get_bearer_token()

    with lock:
        sessions.discard(token)

    return jsonify({
        "ok": True,
        "authenticated": False,
    })


# ============================================================
# DASHBOARD STATUS
# ============================================================

@app.get("/api/status")
@dashboard_auth_required
def api_status():
    return jsonify(snapshot())


# ============================================================
# DASHBOARD CONTROL
# ============================================================

@app.post("/api/control")
@dashboard_auth_required
def api_control():
    data = request.get_json(silent=True) or {}

    with lock:
        # Accept dashboard settings.
        mode = str(data.get("mode", state["mode"])).upper()

        if mode not in ("NORMAL", "SAVING", "CARBON"):
            return json_error(
                "Invalid mode. Use NORMAL, SAVING, or CARBON."
            )

        grid_factor = safe_float(
            data.get(
                "gridFactor_g_per_kWh",
                state["grid_factor_g_per_kwh"],
            ),
            state["grid_factor_g_per_kwh"],
        )

        tariff = safe_float(
            data.get(
                "tariff_per_kWh",
                state["tariff_per_kwh"],
            ),
            state["tariff_per_kwh"],
        )

        threshold = safe_float(
            data.get(
                "carbonThreshold",
                state["carbon_threshold"],
            ),
            state["carbon_threshold"],
        )

        if grid_factor < 0 or tariff < 0 or threshold < 0:
            return json_error("Settings cannot be negative")

        state["mode"] = mode
        state["grid_factor_g_per_kwh"] = grid_factor
        state["tariff_per_kwh"] = tariff
        state["carbon_threshold"] = threshold

        # Explicit load commands are optional.
        # If not supplied, this endpoint does not guess the desired
        # physical relay state from the selected mode.
        has_load_command = (
            "fan_on" in data or "motor_on" in data
        )

        if has_load_command:
            fan_on = safe_bool(
                data.get("fan_on"),
                state["fan_on"],
            )
            motor_on = safe_bool(
                data.get("motor_on"),
                state["motor_on"],
            )

            success, message = send_esp32_control(
                fan_on,
                motor_on,
            )

            if success:
                state["fan_on"] = fan_on
                state["motor_on"] = motor_on

            state["hardware_confirmed"] = False
        else:
            success = False
            message = (
                "Mode and settings updated. "
                "No physical relay command was sent."
            )

        calculate_totals()
        update_timestamp()

    return jsonify({
        "ok": True,
        "mode": mode,
        "esp32Command": (
            "ON" if state["fan_on"] or state["motor_on"] else "OFF"
        ),
        "hardware_confirmed": state["hardware_confirmed"],
        "esp32_command_sent": success,
        "message": message,
    })


# ============================================================
# MATLAB SIMULATION SETTINGS
# ============================================================

@app.get("/api/simsettings")
@simulation_auth_required
def sim_settings():
    with lock:
        return jsonify({
            "ok": True,
            "mode": state["mode"],
            "gridFactor_g_per_kWh": state["grid_factor_g_per_kwh"],
            "tariff_per_kWh": state["tariff_per_kwh"],
            "carbonThreshold": state["carbon_threshold"],
        })


# ============================================================
# MATLAB SIMULATION TELEMETRY
# ============================================================

@app.post("/api/simdata")
@simulation_auth_required
def sim_data():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return json_error("Expected a JSON object")

    with lock:
        state["source"] = "simulation"
        state["simulation"] = True
        state["hardware_confirmed"] = False

        state["fan_on"] = safe_bool(
            data.get("fan_on"),
            state["fan_on"],
        )
        state["motor_on"] = safe_bool(
            data.get("motor_on"),
            state["motor_on"],
        )

        state["fan_voltage"] = safe_float(
            data.get("fan_voltage"),
            state["fan_voltage"],
        )
        state["fan_current"] = safe_float(
            data.get("fan_current"),
            state["fan_current"],
        )
        state["fan_power"] = safe_float(
            data.get("fan_power"),
            state["fan_power"],
        )

        state["motor_voltage"] = safe_float(
            data.get("motor_voltage"),
            state["motor_voltage"],
        )
        state["motor_current"] = safe_float(
            data.get("motor_current"),
            state["motor_current"],
        )
        state["motor_power"] = safe_float(
            data.get("motor_power"),
            state["motor_power"],
        )

        state["energy_kwh"] = max(
            0.0,
            safe_float(
                data.get("energy_kwh"),
                state["energy_kwh"],
            ),
        )

        if "grid_factor_g_per_kwh" in data:
            state["grid_factor_g_per_kwh"] = max(
                0.0,
                safe_float(
                    data["grid_factor_g_per_kwh"],
                    state["grid_factor_g_per_kwh"],
                ),
            )

        if "tariff_per_kwh" in data:
            state["tariff_per_kwh"] = max(
                0.0,
                safe_float(
                    data["tariff_per_kwh"],
                    state["tariff_per_kwh"],
                ),
            )

        if "temperature_c" in data:
            state["temperature_c"] = safe_float(
                data["temperature_c"],
                0.0,
            )

        if "humidity_percent" in data:
            state["humidity_percent"] = safe_float(
                data["humidity_percent"],
                0.0,
            )

        if "mode" in data:
            received_mode = str(data["mode"]).upper()
            if received_mode in ("NORMAL", "SAVING", "CARBON"):
                state["mode"] = received_mode

        calculate_totals()
        update_timestamp()

    return jsonify({
        "ok": True,
        "message": "Simulation telemetry received",
        "source": "simulation",
        "energy_kWh": state["energy_kwh"],
        "power_W": state["total_power"],
        "carbon_g": state["carbon_g"],
        "cost_inr": state["cost_inr"],
    })


# ============================================================
# CONFIGURATION INFORMATION
# ============================================================

@app.get("/api/config")
@dashboard_auth_required
def api_config():
    return jsonify({
        "ok": True,
        "mode": state["mode"],
        "gridFactor_g_per_kWh": state["grid_factor_g_per_kwh"],
        "tariff_per_kWh": state["tariff_per_kwh"],
        "carbonThreshold": state["carbon_threshold"],
        "esp32_configured": bool(ESP32_URL),
    })


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return json_error("API endpoint not found", 404)
    return "Page not found", 404


@app.errorhandler(500)
def internal_error(_error):
    return json_error("Internal server error", 500)


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    print("=" * 58)
    print("       CARBON-AWARE ENERGY MANAGEMENT SYSTEM")
    print("=" * 58)
    print("Dashboard: http://127.0.0.1:5000")
    print("API health: http://127.0.0.1:5000/api/health")
    print("Dashboard login configured:", bool(DASHBOARD_USER and DASHBOARD_PASSWORD))
    print("Simulation key configured:", bool(SIM_KEY))
    print("ESP32 URL configured:", bool(ESP32_URL))
    print("=" * 58)

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True,
    )
