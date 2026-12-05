
import os
import math
import secrets
import threading
from datetime import datetime, timezone
from functools import wraps

import requests
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")

DASHBOARD_USER = os.getenv("EMS_DASHBOARD_USER", "admin")
DASHBOARD_PASSWORD = os.getenv("EMS_DASHBOARD_PASSWORD", "ChangeThisPassword")
SIM_KEY = os.getenv("EMS_SIM_KEY", "")

ESP32_URL = os.getenv("EMS_ESP32_URL", "").rstrip("/")
ESP32_TIMEOUT = float(os.getenv("EMS_ESP32_TIMEOUT", "3"))

VALID_MODES = {"NORMAL", "SAVING", "CARBON", "AUTO"}

lock = threading.RLock()
sessions = set()

settings = {
    "mode": "NORMAL",
    "gridFactor_g_per_kWh": 700.0,
    "tariff_per_kWh": 8.0,
    "carbonThreshold": 500.0,
}

telemetry = {
    "source": "simulation",
    "simulation": True,
    "timestamp": None,
    "voltage_V": 12.0,
    "current_A": 0.0,
    "power_W": 0.0,
    "energy_kWh": 0.0,
    "carbon_g": 0.0,
    "cost_inr": 0.0,
    "fan_on": True,
    "motor_on": True,
    "fan_voltage": 12.0,
    "fan_current": 0.0,
    "fan_power": 0.0,
    "motor_voltage": 12.0,
    "motor_current": 0.0,
    "motor_power": 0.0,
    "temperature_c": None,
    "humidity_percent": None,
    "ina1": {"voltage_V": 12.0, "current_mA": 0.0, "power_W": 0.0, "valid": False},
    "ina2": {"voltage_V": 12.0, "current_mA": 0.0, "power_W": 0.0, "valid": False},
    "wifi_connected": False,
    "esp32_connected": False,
    "oled_connected": False,
    "dht_connected": False,
    "relay_connected": False,
    "hardware_confirmed": False,
    "error": None,
}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def json_error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def finite_number(value, name):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number")

    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")

    if number < 0:
        raise ValueError(f"{name} cannot be negative")

    return number


def authenticated_only(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")

        if scheme.lower() != "bearer" or not token:
            return json_error("Authentication required", 401)

        with lock:
            valid = token in sessions

        if not valid:
            return json_error("Invalid or expired session", 401)

        return func(*args, **kwargs)
    return wrapper


def simulation_key_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not SIM_KEY:
            return json_error("EMS_SIM_KEY is not configured", 503)

        supplied = request.headers.get("X-EMS-SIM-KEY", "")

        if not secrets.compare_digest(supplied, SIM_KEY):
            return json_error("Invalid simulation key", 401)

        return func(*args, **kwargs)
    return wrapper


def get_load_policy(mode, grid_factor=None, threshold=None):
    mode = str(mode).upper()

    policies = {
        "NORMAL": (True, True),
        "SAVING": (True, False),
        "CARBON": (True, False),
        "AUTO": (False, False),
    }

    if mode not in policies:
        raise ValueError("Unsupported operating mode")

    return policies[mode]


def send_esp32_control(fan_on, motor_on):
    if not ESP32_URL:
        return {
            "sent": False,
            "message": "EMS_ESP32_URL is not configured",
        }

    try:
        response = requests.post(
            f"{ESP32_URL}/api/control",
            json={
                "fan_on": bool(fan_on),
                "motor_on": bool(motor_on),
            },
            timeout=ESP32_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

        confirmed = (
            result.get("ok") is True
            and result.get("fan_on") is bool(fan_on)
            and result.get("motor_on") is bool(motor_on)
        )

        return {
            "sent": True,
            "confirmed": confirmed,
            "response": result,
        }

    except (requests.RequestException, ValueError) as exc:
        return {
            "sent": False,
            "confirmed": False,
            "message": str(exc),
        }


def read_esp32_status():
    if not ESP32_URL:
        return {
            "connected": False,
            "wifi_connected": False,
            "relay_connected": False,
            "status": None,
        }

    try:
        response = requests.get(
            f"{ESP32_URL}/api/status",
            timeout=ESP32_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

        connected = result.get("ok") is True

        return {
            "connected": connected,
            "wifi_connected": bool(result.get("wifi_connected", False)),
            "relay_connected": connected,
            "status": result,
        }

    except (requests.RequestException, ValueError):
        return {
            "connected": False,
            "wifi_connected": False,
            "relay_connected": False,
            "status": None,
        }


def calculate_totals(data, grid_factor, tariff):
    fan_power = finite_number(data.get("fan_power", 0), "fan_power")
    motor_power = finite_number(data.get("motor_power", 0), "motor_power")
    fan_current = finite_number(data.get("fan_current", 0), "fan_current")
    motor_current = finite_number(data.get("motor_current", 0), "motor_current")
    fan_voltage = finite_number(data.get("fan_voltage", 12), "fan_voltage")
    motor_voltage = finite_number(data.get("motor_voltage", 12), "motor_voltage")
    energy = finite_number(data.get("energy_kwh", 0), "energy_kwh")

    total_power = fan_power + motor_power
    total_current = fan_current + motor_current

    return {
        "fan_voltage": fan_voltage,
        "fan_current": fan_current,
        "fan_power": fan_power,
        "motor_voltage": motor_voltage,
        "motor_current": motor_current,
        "motor_power": motor_power,
        "voltage_V": fan_voltage,
        "current_A": total_current / 1000.0,
        "power_W": total_power,
        "energy_kWh": energy,
        "carbon_g": energy * grid_factor,
        "cost_inr": energy * tariff,
    }


def snapshot():
    with lock:
        result = dict(telemetry)
        result["ina1"] = dict(telemetry["ina1"])
        result["ina2"] = dict(telemetry["ina2"])
        result.update(settings)

    hardware = read_esp32_status()
    result["esp32_connected"] = hardware["connected"]
    result["wifi_connected"] = hardware["wifi_connected"]
    result["relay_connected"] = hardware["relay_connected"]
    result["hardware_confirmed"] = hardware["connected"]

    if hardware["status"]:
        result["fan_on"] = bool(hardware["status"].get("fan_on", result["fan_on"]))
        result["motor_on"] = bool(hardware["status"].get("motor_on", result["motor_on"]))

    return result


@app.get("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "ok": True,
        "service": "Carbon-Aware EMS Backend",
        "timestamp": now_iso(),
    })


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", ""))
    password = str(data.get("password", ""))

    if (
        not secrets.compare_digest(username, DASHBOARD_USER)
        or not secrets.compare_digest(password, DASHBOARD_PASSWORD)
    ):
        return json_error("Invalid username or password", 401)

    token = secrets.token_urlsafe(32)

    with lock:
        sessions.add(token)

    return jsonify({"authenticated": True, "token": token})


@app.post("/api/logout")
@authenticated_only
def logout():
    _, _, token = request.headers.get("Authorization", "").partition(" ")

    with lock:
        sessions.discard(token)

    return jsonify({"ok": True})


@app.get("/api/status")
@authenticated_only
def status():
    return jsonify(snapshot())


@app.post("/api/control")
@authenticated_only
def control():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return json_error("A JSON object is required")

    try:
        with lock:
            mode = str(data.get("mode", settings["mode"])).upper()

            if mode not in VALID_MODES:
                return json_error("Invalid operating mode")

            grid_factor = finite_number(
                data.get("gridFactor_g_per_kWh", settings["gridFactor_g_per_kWh"]),
                "gridFactor_g_per_kWh",
            )
            tariff = finite_number(
                data.get("tariff_per_kWh", settings["tariff_per_kWh"]),
                "tariff_per_kWh",
            )
            threshold = finite_number(
                data.get("carbonThreshold", settings["carbonThreshold"]),
                "carbonThreshold",
            )

            fan_on, motor_on = get_load_policy(mode)

            settings.update({
                "mode": mode,
                "gridFactor_g_per_kWh": grid_factor,
                "tariff_per_kWh": tariff,
                "carbonThreshold": threshold,
            })

        esp32_result = send_esp32_control(fan_on, motor_on)

        with lock:
            telemetry["fan_on"] = fan_on
            telemetry["motor_on"] = motor_on
            telemetry["error"] = (
                None if esp32_result["confirmed"]
                else esp32_result.get("message", "ESP32 relay confirmation unavailable")
            )

        return jsonify({
            "ok": True,
            "mode": mode,
            "fan_on": fan_on,
            "motor_on": motor_on,
            "esp32Command": esp32_result,
            "message": (
                "Settings updated and relay states confirmed"
                if esp32_result["confirmed"]
                else "Settings updated; physical relay operation is not confirmed"
            ),
        })

    except ValueError as exc:
        return json_error(str(exc))


@app.get("/api/simsettings")
@simulation_key_required
def simsettings():
    with lock:
        return jsonify(dict(settings))


@app.post("/api/simdata")
@simulation_key_required
def simdata():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return json_error("A JSON object is required")

    try:
        with lock:
            mode = str(data.get("mode", settings["mode"])).upper()

            if mode not in VALID_MODES:
                return json_error("Invalid operating mode")

            grid_factor = finite_number(
                data.get("grid_factor_g_per_kwh", settings["gridFactor_g_per_kWh"]),
                "grid_factor_g_per_kwh",
            )
            tariff = finite_number(
                data.get("tariff_per_kwh", settings["tariff_per_kWh"]),
                "tariff_per_kwh",
            )
            threshold = finite_number(
                data.get("carbon_threshold", settings["carbonThreshold"]),
                "carbon_threshold",
            )

            expected_fan, expected_motor = get_load_policy(mode)

            fan_on = data.get("fan_on", expected_fan)
            motor_on = data.get("motor_on", expected_motor)

            if not isinstance(fan_on, bool) or not isinstance(motor_on, bool):
                return json_error("fan_on and motor_on must be booleans")

            if fan_on != expected_fan or motor_on != expected_motor:
                return json_error("Load states do not match the selected mode")

            totals = calculate_totals(data, grid_factor, tariff)

            temperature = data.get("temperature_c")
            humidity = data.get("humidity_percent")

            if temperature is not None:
                temperature = float(temperature)
                if not math.isfinite(temperature):
                    raise ValueError("Invalid temperature")

            if humidity is not None:
                humidity = float(humidity)
                if not math.isfinite(humidity) or not 0 <= humidity <= 100:
                    raise ValueError("Invalid humidity")

            settings.update({
                "mode": mode,
                "gridFactor_g_per_kWh": grid_factor,
                "tariff_per_kWh": tariff,
                "carbonThreshold": threshold,
            })

            telemetry.update({
                **totals,
                "source": "simulation",
                "simulation": True,
                "timestamp": now_iso(),
                "fan_on": fan_on,
                "motor_on": motor_on,
                "temperature_c": temperature,
                "humidity_percent": humidity,
                "ina1": {
                    "voltage_V": totals["fan_voltage"],
                    "current_mA": totals["fan_current"],
                    "power_W": totals["fan_power"],
                    "valid": True,
                },
                "ina2": {
                    "voltage_V": totals["motor_voltage"],
                    "current_mA": totals["motor_current"],
                    "power_W": totals["motor_power"],
                    "valid": True,
                },
                "error": None,
            })

        return jsonify({
            "ok": True,
            "message": "Simulation telemetry updated",
            "mode": mode,
        })

    except (TypeError, ValueError) as exc:
        return json_error(f"Invalid simulation telemetry: {exc}")


@app.get("/api/config")
@authenticated_only
def config():
    with lock:
        current_settings = dict(settings)

    return jsonify({
        "modes": sorted(VALID_MODES),
        "settings": current_settings,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
