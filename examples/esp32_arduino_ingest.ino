/*
 * ESP32 Arduino Example for NotebookLM-Unified-API (/v1/device/ingest & /v1/device/ask)
 * Configure WiFi & host URL before flashing.
 */
#include <WiFi.h>
#include <HTTPClient.h>

const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";
const char* API_BASE  = "http://192.168.1.50:8788/v1";
const char* API_KEY   = "YOUR_NLM_API_KEY";
const char* NOTEBOOK  = "YOUR_NOTEBOOK_ID";

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
  }

  // 1. Push compact sensor telemetry note directly into NotebookLM
  HTTPClient http;
  http.begin(String(API_BASE) + "/device/ingest");
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-API-Key", API_KEY);

  String payload = "{\"nb\":\"" + String(NOTEBOOK) + "\",\"title\":\"ESP32 Telemetry\",\"text\":\"Temp=24.6C Humidity=51%\"}";
  int code = http.POST(payload);
  Serial.printf("Ingest HTTP %d: %s\n", code, http.getString().c_str());
  http.end();
}

void loop() {
  delay(60000);
}
