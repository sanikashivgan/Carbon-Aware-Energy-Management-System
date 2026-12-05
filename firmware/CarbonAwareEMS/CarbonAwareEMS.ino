
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>

// ============================================================
// WIFI CONFIGURATION
// ============================================================

const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// ============================================================
// HARDWARE PIN CONFIGURATION
// ============================================================

// Verify these pins against your actual wiring.
#define FAN_RELAY_PIN   26
#define MOTOR_RELAY_PIN 27

// Most relay modules are active LOW.
// Change to false if your relay module is active HIGH.
const bool RELAY_ACTIVE_LOW = true;

// ============================================================
// SERVER
// ============================================================

WebServer server(80);

// ============================================================
// LOAD STATES
// ============================================================

bool fanState = false;
bool motorState = false;

// ============================================================
// RELAY CONTROL
// ============================================================

void setRelay(int pin, bool enabled) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(pin, enabled ? LOW : HIGH);
  } else {
    digitalWrite(pin, enabled ? HIGH : LOW);
  }
}

void updateRelays() {
  setRelay(FAN_RELAY_PIN, fanState);
  setRelay(MOTOR_RELAY_PIN, motorState);
}

// ============================================================
// JSON RESPONSE
// ============================================================

void sendJson(int statusCode, JsonDocument& document) {
  String response;
  serializeJson(document, response);
  server.send(statusCode, "application/json", response);
}

// ============================================================
// ROOT ENDPOINT
// ============================================================

void handleRoot() {
  JsonDocument doc;

  doc["ok"] = true;
  doc["device"] = "Carbon-Aware EMS ESP32";
  doc["ip"] = WiFi.localIP().toString();

  sendJson(200, doc);
}

// ============================================================
// STATUS ENDPOINT
// ============================================================

void handleStatus() {
  JsonDocument doc;

  doc["ok"] = true;
  doc["source"] = "hardware";
  doc["fan_on"] = fanState;
  doc["motor_on"] = motorState;
  doc["wifi_connected"] = WiFi.status() == WL_CONNECTED;
  doc["ip"] = WiFi.localIP().toString();

  sendJson(200, doc);
}

// ============================================================
// CONTROL ENDPOINT
// ============================================================

void handleControl() {
  if (!server.hasArg("plain")) {
    JsonDocument errorDoc;
    errorDoc["ok"] = false;
    errorDoc["error"] = "Missing JSON request body";
    sendJson(400, errorDoc);
    return;
  }

  JsonDocument doc;

  DeserializationError error = deserializeJson(
    doc,
    server.arg("plain")
  );

  if (error) {
    JsonDocument errorDoc;
    errorDoc["ok"] = false;
    errorDoc["error"] = "Invalid JSON";
    sendJson(400, errorDoc);
    return;
  }

  if (!doc["fan_on"].is<bool>() ||
      !doc["motor_on"].is<bool>()) {
    JsonDocument errorDoc;
    errorDoc["ok"] = false;
    errorDoc["error"] = "fan_on and motor_on must be boolean";
    sendJson(400, errorDoc);
    return;
  }

  fanState = doc["fan_on"].as<bool>();
  motorState = doc["motor_on"].as<bool>();

  updateRelays();

  JsonDocument response;
  response["ok"] = true;
  response["fan_on"] = fanState;
  response["motor_on"] = motorState;
  response["message"] = "Relay output commands updated";

  sendJson(200, response);
}

// ============================================================
// NOT FOUND
// ============================================================

void handleNotFound() {
  JsonDocument doc;

  doc["ok"] = false;
  doc["error"] = "Endpoint not found";

  sendJson(404, doc);
}

// ============================================================
// WIFI CONNECTION
// ============================================================

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");

  unsigned long startTime = millis();

  while (WiFi.status() != WL_CONNECTED &&
         millis() - startTime < 20000) {
    delay(500);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("WiFi connected");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println();
    Serial.println("WiFi connection failed");
  }
}

// ============================================================
// SETUP
// ============================================================

void setup() {
  Serial.begin(115200);

  pinMode(FAN_RELAY_PIN, OUTPUT);
  pinMode(MOTOR_RELAY_PIN, OUTPUT);

  // Start with both loads OFF.
  fanState = false;
  motorState = false;
  updateRelays();

  connectWiFi();

  server.on("/", HTTP_GET, handleRoot);
  server.on("/api/status", HTTP_GET, handleStatus);
  server.on("/api/control", HTTP_POST, handleControl);
  server.onNotFound(handleNotFound);

  server.begin();

  Serial.println("EMS HTTP server started");
}

// ============================================================
// LOOP
// ============================================================

void loop() {
  server.handleClient();

  if (WiFi.status() != WL_CONNECTED) {
    static unsigned long lastReconnect = 0;

    if (millis() - lastReconnect > 10000) {
      lastReconnect = millis();
      WiFi.reconnect();
    }
  }
}
