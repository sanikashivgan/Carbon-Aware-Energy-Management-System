
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>

// Configure locally. Do not commit real Wi-Fi credentials.
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

#define FAN_RELAY_PIN 26
#define MOTOR_RELAY_PIN 27

const bool RELAY_ACTIVE_LOW = true;

WebServer server(80);

bool fanState = false;
bool motorState = false;

void setRelay(int pin, bool enabled) {
  digitalWrite(
    pin,
    RELAY_ACTIVE_LOW
      ? (enabled ? LOW : HIGH)
      : (enabled ? HIGH : LOW)
  );
}

void updateRelays() {
  setRelay(FAN_RELAY_PIN, fanState);
  setRelay(MOTOR_RELAY_PIN, motorState);
}

void sendJson(int code, JsonDocument& doc) {
  String output;
  serializeJson(doc, output);
  server.send(code, "application/json", output);
}

void handleRoot() {
  JsonDocument doc;
  doc["ok"] = true;
  doc["device"] = "Carbon-Aware EMS ESP32";
  doc["ip"] = WiFi.localIP().toString();
  sendJson(200, doc);
}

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

void handleControl() {
  if (!server.hasArg("plain")) {
    JsonDocument doc;
    doc["ok"] = false;
    doc["error"] = "Missing JSON request body";
    sendJson(400, doc);
    return;
  }

  JsonDocument input;
  DeserializationError error =
    deserializeJson(input, server.arg("plain"));

  if (error) {
    JsonDocument doc;
    doc["ok"] = false;
    doc["error"] = "Invalid JSON";
    sendJson(400, doc);
    return;
  }

  if (!input["fan_on"].is<bool>() ||
      !input["motor_on"].is<bool>()) {
    JsonDocument doc;
    doc["ok"] = false;
    doc["error"] = "fan_on and motor_on must be boolean";
    sendJson(400, doc);
    return;
  }

  fanState = input["fan_on"].as<bool>();
  motorState = input["motor_on"].as<bool>();

  updateRelays();

  JsonDocument response;
  response["ok"] = true;
  response["fan_on"] = fanState;
  response["motor_on"] = motorState;
  response["message"] = "Relay output commands updated";

  sendJson(200, response);
}

void handleNotFound() {
  JsonDocument doc;
  doc["ok"] = false;
  doc["error"] = "Endpoint not found";
  sendJson(404, doc);
}

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to Wi-Fi");

  unsigned long start = millis();

  while (WiFi.status() != WL_CONNECTED &&
         millis() - start < 20000) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("Wi-Fi connected");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("Wi-Fi connection failed");
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(FAN_RELAY_PIN, OUTPUT);
  pinMode(MOTOR_RELAY_PIN, OUTPUT);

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

void loop() {
  server.handleClient();

  static unsigned long lastReconnect = 0;

  if (WiFi.status() != WL_CONNECTED &&
      millis() - lastReconnect >= 10000) {
    lastReconnect = millis();
    WiFi.reconnect();
  }
}
