
"use strict";

/* ============================================================
   CARBON-AWARE EMS DASHBOARD
   Frontend API integration
   Modes: NORMAL, SAVING, CARBON, AUTO
   ============================================================ */

const CONFIG = {
    API_BASE: "",
    REFRESH_MS: 2000,
    REQUEST_TIMEOUT_MS: 7000,
    CHART_POINTS: 30
};

const state = {
    token: null,
    authenticated: false,
    mode: "NORMAL",
    source: "unknown",
    powerHistory: [],
    carbonHistory: [],
    timeLabels: [],
    powerChart: null,
    carbonChart: null,
    refreshing: false
};

const $ = (id) => document.getElementById(id);

const apiUrl = (path) => CONFIG.API_BASE + path;

function setText(id, value) {
    const element = $(id);
    if (element) element.textContent = value;
}

function show(element, visible) {
    if (element) {
        element.style.display = visible ? "" : "none";
    }
}

function formatNumber(value, digits = 2) {
    const number = Number(value);
    return Number.isFinite(number) ? number.toFixed(digits) : "--";
}

function formatINR(value) {
    return "₹" + formatNumber(value, 2);
}

function getHeaders(json = false) {
    const headers = {};

    if (json) {
        headers["Content-Type"] = "application/json";
    }

    if (state.token) {
        headers.Authorization = `Bearer ${state.token}`;
    }

    return headers;
}

async function apiRequest(path, options = {}) {
    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(),
        CONFIG.REQUEST_TIMEOUT_MS
    );

    try {
        const response = await fetch(apiUrl(path), {
            ...options,
            headers: {
                ...getHeaders(Boolean(options.body)),
                ...(options.headers || {})
            },
            signal: controller.signal
        });

        const result = await response.json().catch(() => ({}));

        if (response.status === 401) {
            if (state.authenticated) {
                logout(false);
            }
            throw new Error("Session expired. Please log in again.");
        }

        if (!response.ok) {
            throw new Error(
                result.error || `Server error: ${response.status}`
            );
        }

        return result;

    } finally {
        clearTimeout(timeout);
    }
}

/* ============================================================
   LOGIN
   ============================================================ */

async function login(event) {
    if (event) event.preventDefault();

    const username = $("username")?.value.trim();
    const password = $("password")?.value;

    if (!username || !password) {
        setText("loginError", "Enter username and password.");
        return;
    }

    try {
        setText("loginError", "Connecting...");

        const response = await apiRequest("/api/login", {
            method: "POST",
            body: JSON.stringify({ username, password })
        });

        if (!response.token) {
            throw new Error("Server did not return a login token.");
        }

        state.token = response.token;
        state.authenticated = true;

        const passwordField = $("password");
        if (passwordField) passwordField.value = "";

        show($("loginPage"), false);
        show($("dashboardPage"), true);

        setText("loginError", "");

        initializeDashboard();
        await refreshDashboard();

    } catch (error) {
        setText("loginError", error.message);
    }
}

/* ============================================================
   LOGOUT
   ============================================================ */

async function logout(callServer = true) {
    if (callServer && state.token) {
        try {
            await apiRequest("/api/logout", {
                method: "POST"
            });
        } catch (error) {
            console.warn("Logout request failed:", error.message);
        }
    }

    state.token = null;
    state.authenticated = false;

    show($("dashboardPage"), false);
    show($("loginPage"), true);

    setText("loginError", "");
}

/* ============================================================
   DASHBOARD INITIALIZATION
   ============================================================ */

function initializeDashboard() {
    initializeCharts();
    initializeNavigation();
    initializeControls();

    if (state.refreshTimer) {
        clearInterval(state.refreshTimer);
    }

    state.refreshTimer = setInterval(
        refreshDashboard,
        CONFIG.REFRESH_MS
    );
}

/* ============================================================
   CHARTS
   ============================================================ */

function initializeCharts() {
    if (typeof Chart === "undefined") {
        console.warn("Chart.js not available.");
        return;
    }

    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
            legend: {
                labels: {
                    color: "#93a4bc"
                }
            }
        },
        scales: {
            x: {
                ticks: { color: "#93a4bc" },
                grid: { color: "rgba(147,164,188,0.10)" }
            },
            y: {
                ticks: { color: "#93a4bc" },
                grid: { color: "rgba(147,164,188,0.10)" },
                beginAtZero: true
            }
        }
    };

    const powerCanvas = $("powerChart");
    const carbonCanvas = $("carbonChart");

    if (powerCanvas) {
        if (state.powerChart) state.powerChart.destroy();

        state.powerChart = new Chart(powerCanvas, {
            type: "line",
            data: {
                labels: [],
                datasets: [{
                    label: "Power (W)",
                    data: [],
                    borderColor: "#60a5fa",
                    backgroundColor: "rgba(96,165,250,0.12)",
                    fill: true,
                    tension: 0.35
                }]
            },
            options: structuredClone(commonOptions)
        });
    }

    if (carbonCanvas) {
        if (state.carbonChart) state.carbonChart.destroy();

        state.carbonChart = new Chart(carbonCanvas, {
            type: "line",
            data: {
                labels: [],
                datasets: [{
                    label: "Carbon (g CO₂)",
                    data: [],
                    borderColor: "#34d399",
                    backgroundColor: "rgba(52,211,153,0.10)",
                    fill: true,
                    tension: 0.35
                }]
            },
            options: structuredClone(commonOptions)
        });
    }
}

function updateCharts(data) {
    const now = new Date().toLocaleTimeString();

    state.timeLabels.push(now);
    state.powerHistory.push(Number(data.power_W) || 0);
    state.carbonHistory.push(Number(data.carbon_g) || 0);

    while (state.timeLabels.length > CONFIG.CHART_POINTS) {
        state.timeLabels.shift();
        state.powerHistory.shift();
        state.carbonHistory.shift();
    }

    if (state.powerChart) {
        state.powerChart.data.labels = [...state.timeLabels];
        state.powerChart.data.datasets[0].data = [...state.powerHistory];
        state.powerChart.update("none");
    }

    if (state.carbonChart) {
        state.carbonChart.data.labels = [...state.timeLabels];
        state.carbonChart.data.datasets[0].data = [...state.carbonHistory];
        state.carbonChart.update("none");
    }
}

/* ============================================================
   TELEMETRY NORMALIZATION
   ============================================================ */

function normalizeTelemetry(raw) {
    const fan = raw.ina1 || {};
    const motor = raw.ina2 || {};

    return {
        source: raw.source || "unknown",
        mode: raw.mode || "NORMAL",

        fanOn: Boolean(raw.fan_on ?? fan.on),
        motorOn: Boolean(raw.motor_on ?? motor.on),

        fanVoltage: Number(fan.voltage_V ?? raw.fan_voltage ?? 0),
        fanCurrent: Number(fan.current_mA ?? raw.fan_current ?? 0),
        fanPower: Number(fan.power_W ?? raw.fan_power ?? 0),

        motorVoltage: Number(motor.voltage_V ?? raw.motor_voltage ?? 0),
        motorCurrent: Number(motor.current_mA ?? raw.motor_current ?? 0),
        motorPower: Number(motor.power_W ?? raw.motor_power ?? 0),

        voltage: Number(raw.voltage_V ?? 0),
        current: Number(raw.current_A ?? 0),
        power: Number(raw.power_W ?? 0),
        energy: Number(raw.energy_kWh ?? 0),
        carbon: Number(raw.carbon_g ?? 0),
        cost: Number(raw.cost_inr ?? 0),

        temperature: raw.temperature_C,
        humidity: raw.humidity_percent,

        gridFactor: Number(raw.gridFactor_g_per_kWh ?? 700),
        tariff: Number(raw.tariff_per_kWh ?? 8),

        esp32Connected: Boolean(raw.esp32_connected),
        hardwareConfirmed: Boolean(raw.hardware_confirmed),
        error: raw.last_error || null
    };
}

/* ============================================================
   DASHBOARD UPDATE
   ============================================================ */

function updateDashboard(data) {
    setText("voltageValue", formatNumber(data.voltage, 2) + " V");
    setText("currentValue", formatNumber(data.current, 3) + " A");
    setText("powerValue", formatNumber(data.power, 2) + " W");
    setText("energyValue", formatNumber(data.energy, 6) + " kWh");
    setText("carbonValue", formatNumber(data.carbon, 3) + " g");
    setText("costValue", formatINR(data.cost));

    setText("fanVoltage", formatNumber(data.fanVoltage, 2) + " V");
    setText("fanCurrent", formatNumber(data.fanCurrent, 2) + " mA");
    setText("fanPower", formatNumber(data.fanPower, 2) + " W");

    setText("motorVoltage", formatNumber(data.motorVoltage, 2) + " V");
    setText("motorCurrent", formatNumber(data.motorCurrent, 2) + " mA");
    setText("motorPower", formatNumber(data.motorPower, 2) + " W");

    setText(
        "temperatureValue",
        data.temperature === null || data.temperature === undefined
            ? "-- °C"
            : formatNumber(data.temperature, 1) + " °C"
    );

    setText(
        "humidityValue",
        data.humidity === null || data.humidity === undefined
            ? "-- %"
            : formatNumber(data.humidity, 1) + " %"
    );

    setText("activeMode", data.mode);
    setText("relayStatus", `Fan: ${data.fanOn ? "ON" : "OFF"} | Motor: ${data.motorOn ? "ON" : "OFF"}`);

    setText(
        "wifiStatus",
        data.esp32Connected ? "CONNECTED" : "NOT CONFIRMED"
    );

    setText(
        "relaySystemStatus",
        data.hardwareConfirmed ? "CONFIRMED" : "NOT VERIFIED"
    );

    setText(
        "backendStatus",
        "CONNECTED"
    );

    setText(
        "sourceStatus",
        data.source.toUpperCase()
    );

    setText(
        "ina1Status",
        data.source === "simulation" ? "SIMULATED" : "NOT VERIFIED"
    );

    setText(
        "ina2Status",
        data.source === "simulation" ? "SIMULATED" : "NOT VERIFIED"
    );

    setText(
        "dhtStatus",
        data.temperature !== null && data.humidity !== null
            ? "DATA RECEIVED"
            : "NOT VERIFIED"
    );

    setText(
        "oledStatus",
        "NOT REPORTED"
    );

    setText(
        "errorMessage",
        data.error || "No reported backend error"
    );

    const modeSelect = $("modeSelect");
    if (modeSelect && ["NORMAL", "SAVING", "CARBON", "AUTO"].includes(data.mode)) {
        modeSelect.value = data.mode;
    }

    const gridInput = $("gridFactor");
    if (gridInput) gridInput.value = data.gridFactor;

    const tariffInput = $("tariff");
    if (tariffInput) tariffInput.value = data.tariff;

    const thresholdInput = $("carbonThreshold");
    if (thresholdInput) thresholdInput.value = 500;

    updateSourceBanner(data.source);
    updateCharts({
        power_W: data.power,
        carbon_g: data.carbon
    });
}

/* ============================================================
   SOURCE BANNER
   ============================================================ */

function updateSourceBanner(source) {
    const banner = $("sourceBanner");
    if (!banner) return;

    const messages = {
        simulation: "SIMULATION MODE — Electrical values are simulated.",
        hardware: "HARDWARE MODE — Verify sensor readings before relying on them.",
        hybrid: "HYBRID MODE — Simulation and hardware data may be combined.",
        unknown: "SOURCE UNKNOWN — Waiting for telemetry."
    };

    banner.textContent = messages[source] || messages.unknown;
    banner.dataset.source = source;
}

/* ============================================================
   DASHBOARD REFRESH
   ============================================================ */

async function refreshDashboard() {
    if (!state.authenticated || state.refreshing) return;

    state.refreshing = true;

    try {
        const raw = await apiRequest("/api/status");
        const data = normalizeTelemetry(raw);

        state.source = data.source;
        state.mode = data.mode;

        updateDashboard(data);

    } catch (error) {
        setText("backendStatus", "DISCONNECTED");
        setText("errorMessage", error.message);
    } finally {
        state.refreshing = false;
    }
}

/* ============================================================
   CONTROL SETTINGS
   ============================================================ */

function initializeControls() {
    const applyButton = $("applySettings");

    if (applyButton) {
        applyButton.addEventListener("click", applyControls);
    }

    const modeSelect = $("modeSelect");

    if (modeSelect) {
        modeSelect.addEventListener("change", () => {
            state.mode = modeSelect.value;
        });
    }
}

async function applyControls() {
    const mode = $("modeSelect")?.value || "NORMAL";

    const gridFactor = Number($("gridFactor")?.value ?? 700);
    const tariff = Number($("tariff")?.value ?? 8);
    const threshold = Number($("carbonThreshold")?.value ?? 500);

    if (!["NORMAL", "SAVING", "CARBON", "AUTO"].includes(mode)) {
        alert("Invalid energy management mode.");
        return;
    }

    if (
        !Number.isFinite(gridFactor) ||
        !Number.isFinite(tariff) ||
        !Number.isFinite(threshold) ||
        gridFactor < 0 ||
        tariff < 0 ||
        threshold < 0
    ) {
        alert("Enter valid non-negative settings.");
        return;
    }

    try {
        const response = await apiRequest("/api/control", {
            method: "POST",
            body: JSON.stringify({
                mode: mode,
                gridFactor_g_per_kWh: gridFactor,
                tariff_per_kWh: tariff,
                carbonThreshold: threshold
            })
        });

        state.mode = mode;

        alert(
            response.message ||
            "EMS settings updated. Physical relay operation is not confirmed."
        );

        await refreshDashboard();

    } catch (error) {
        alert("Unable to apply settings: " + error.message);
    }
}

/* ============================================================
   NAVIGATION
   ============================================================ */

function initializeNavigation() {
    const links = document.querySelectorAll("[data-section]");
    const sections = document.querySelectorAll(".dashboard-section");

    links.forEach(link => {
        link.addEventListener("click", () => {
            const target = link.dataset.section;

            links.forEach(item => item.classList.remove("active"));
            link.classList.add("active");

            sections.forEach(section => {
                section.classList.toggle(
                    "active",
                    section.id === target
                );
            });
        });
    });
}

/* ============================================================
   EVENT LISTENERS
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
    const loginForm = $("loginForm");

    if (loginForm) {
        loginForm.addEventListener("submit", login);
    }

    const logoutButton = $("logoutButton");

    if (logoutButton) {
        logoutButton.addEventListener("click", () => logout(true));
    }

    show($("loginPage"), true);
    show($("dashboardPage"), false);
});
