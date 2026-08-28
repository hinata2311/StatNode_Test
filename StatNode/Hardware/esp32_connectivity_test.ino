/*
  StatNode - ESP32 to Backend Connectivity Test (no sensor needed)
  --------------------------------------------------------------------
  This is a DELIBERATELY minimal sketch - it does not touch the RS485
  sensor at all. Its only job is to prove the ESP32 can connect to WiFi
  and successfully send a reading to your backend.

  Why this matters right now: since the physical sensor still has an
  unresolved power issue, testing the full firmware means you can't
  tell whether a failure is the sensor, or the network/backend
  connection. This sketch isolates that - if THIS works, you know for
  certain the network and backend side is fine, and the sensor is the
  only remaining problem to solve.

  It sends one FAKE, hardcoded reading, repeated every 10 seconds, so
  you can watch it show up in your real database (check with a
  Postman/curl call to GET /readings, or open the Streamlit dashboard).

  Libraries needed: ArduinoJson (install via Arduino IDE Library Manager)
  WiFi.h and HTTPClient.h come built in with the ESP32 board package.
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// ---------------- CHANGE THESE THREE VALUES ----------------
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Your Mac's actual local IP - get it with `ipconfig getifaddr en0`
// Must match what your backend is running on with --host 0.0.0.0
const char* API_URL = "http://192.168.1.23:8000/reading";
// -------------------------------------------------------------

const unsigned long WIFI_CONNECT_TIMEOUT_MS = 10000;
const unsigned long SEND_INTERVAL_MS = 10000; // every 10 seconds
unsigned long lastSendTime = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("=== StatNode connectivity test ===");
  Serial.println("(This sketch does NOT use the sensor - WiFi/backend only)");

  connectWiFi();
}

void loop() {
  if (millis() - lastSendTime >= SEND_INTERVAL_MS) {
    lastSendTime = millis();
    sendFakeReading();
  }
}

void connectWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long startAttempt = millis();

  while (WiFi.status() != WL_CONNECTED) {
    if (millis() - startAttempt >= WIFI_CONNECT_TIMEOUT_MS) {
      Serial.println("\nFAILED to connect to WiFi after 10 seconds.");
      Serial.println("Check your WIFI_SSID and WIFI_PASSWORD, and that");
      Serial.println("your phone/laptop can also see this network.");
      return;
    }
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi connected!");
  Serial.print("ESP32's own IP address: ");
  Serial.println(WiFi.localIP());
  Serial.println("(This confirms the ESP32 itself is on the network.)");
}

void sendFakeReading() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected - skipping send. Retrying WiFi...");
    connectWiFi();
    return;
  }

  // Fixed, fake values - NOT from a real sensor. Just enough to prove
  // the POST request itself works end-to-end.
  StaticJsonDocument<256> doc;
  JsonObject npk = doc.createNestedObject("npk");
  npk["n"] = 24.5;
  npk["p"] = 31.2;
  npk["k"] = 68.0;
  doc["ph"] = 6.1;
  doc["moisture"] = 27.5;
  doc["lat"] = 11.5564;
  doc["lng"] = 104.9282;

  String payload;
  serializeJson(doc, payload);

  Serial.println("---- Sending test reading ----");
  Serial.println(payload);

  HTTPClient http;
  http.begin(API_URL);
  http.addHeader("Content-Type", "application/json");

  int httpCode = http.POST(payload);

  if (httpCode > 0) {
    String response = http.getString();
    Serial.printf("SUCCESS - HTTP status: %d\n", httpCode);
    Serial.println("Backend response: " + response);
    Serial.println(">>> Check your database/dashboard now - this reading should appear! <<<");
  } else {
    Serial.printf("FAILED - HTTP error: %s\n", http.errorToString(httpCode).c_str());
    Serial.println("Common causes:");
    Serial.println("  - API_URL has the wrong IP address");
    Serial.println("  - Backend isn't running, or running without --host 0.0.0.0");
    Serial.println("  - Phone/ESP32 and Mac aren't on the same WiFi network");
  }

  http.end();
  Serial.println();
}
