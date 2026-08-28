#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <HardwareSerial.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ================= USER CONFIGURATION =================
const char* WIFI_SSID = "solida";
const char* WIFI_PASSWORD = "daaaaaaa";
// Point to your FastAPI /reading endpoint (replace IP with your computer's local IP or domain)
const char* BACKEND_URL = "http://172.20.10.8:8000/reading";

const unsigned long WIFI_CONNECT_TIMEOUT_MS = 10000; // give up after 10s, don't hang forever

// GPS Coordinates for this measurement point
const float LATITUDE = 11.5564;
const float LONGITUDE = 104.9282;

// --- RS485 Config ---
#define RS485_RX 16      // ESP32 UART2 RX  <- RO of MAX485
#define RS485_TX 17      // ESP32 UART2 TX  -> DI of MAX485
#define RS485_DE 4       // DE + RE tied together
#define BAUD 9600
#define SLAVE 0x02       // Sensor Modbus address

// --- OLED Config ---
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDR 0x3C   // Change to 0x3D if screen is blank
#define OLED_SDA 21
#define OLED_SCL 22

// ================= OBJECTS & GLOBALS =================
HardwareSerial RS485(2);
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

float g_moisture = 0, g_temp = 0, g_ph = 0;
uint16_t g_ec = 0, g_n = 0, g_p = 0, g_k = 0;
bool g_valid = false;
bool g_wifiConnected = false;

// CRC16 Checksum Calculation
uint16_t crc16(uint8_t *data, uint8_t len) {
  uint16_t crc = 0xFFFF;
  for (uint8_t i = 0; i < len; i++) {
    crc ^= data[i];
    for (uint8_t b = 0; b < 8; b++) {
      if (crc & 1) crc = (crc >> 1) ^ 0xA001;
      else         crc >>= 1;
    }
  }
  return crc;
}

// ================= SETUP =================
void setup() {
  Serial.begin(115200);
  RS485.begin(BAUD, SERIAL_8N1, RS485_RX, RS485_TX);
  pinMode(RS485_DE, OUTPUT);
  digitalWrite(RS485_DE, LOW);

  // Initialize OLED
  Wire.begin(OLED_SDA, OLED_SCL);
  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    Serial.println("OLED not found - check address/wiring");
  } else {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(0, 0);
    display.println("StatNode");
    display.println("Connecting WiFi...");
    display.display();
  }

  // Connect to Wi-Fi, with a timeout so the sensor/OLED still work if
  // WiFi is unavailable - FIXED: this used to loop forever with no
  // timeout, which would hang here permanently if WiFi never connected.
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  unsigned long startAttempt = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - startAttempt < WIFI_CONNECT_TIMEOUT_MS) {
    delay(500);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    g_wifiConnected = true;
    Serial.println("\nWiFi Connected! IP: " + WiFi.localIP().toString());
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("StatNode Ready");
    display.println(WiFi.localIP().toString());
    display.display();
  } else {
    g_wifiConnected = false;
    Serial.println("\nNo WiFi - continuing without it. Sensor + OLED still work.");
    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("StatNode Ready");
    display.println("No WiFi");
    display.display();
  }

  delay(1000);
}

// ================= OLED UPDATE =================
void updateDisplay() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setCursor(0, 0);
  if (!g_valid) {
    display.println("Sensor error");
    display.println("No/short reply");
    display.display();
    return;
  }
  display.printf("Moist: %.1f%%\n", g_moisture);
  display.printf("Temp : %.1f C\n", g_temp);
  display.printf("EC   : %u\n", g_ec);
  display.printf("pH   : %.1f\n", g_ph);
  display.printf("N:%u P:%u K:%u\n", g_n, g_p, g_k);
  display.println(g_wifiConnected ? "WiFi: sent" : "WiFi: offline");
  display.display();
}

// ================= SEND HTTP POST TO FASTAPI =================
void postReadingToBackend() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected. Skipping upload.");
    return;
  }

  HTTPClient http;
  http.begin(BACKEND_URL);
  http.addHeader("Content-Type", "application/json");

  // Create JSON matching ReadingIn schema in main.py
  StaticJsonDocument<384> doc;

  JsonObject npk = doc.createNestedObject("npk");
  npk["n"] = g_n;
  npk["p"] = g_p;
  npk["k"] = g_k;

  doc["ph"] = g_ph;
  doc["moisture"] = g_moisture;
  doc["temperature"] = g_temp;
  doc["ec"] = g_ec;
  doc["lat"] = LATITUDE;
  doc["lng"] = LONGITUDE;

  String jsonPayload;
  serializeJson(doc, jsonPayload);
  int httpCode = http.POST(jsonPayload);
  if (httpCode > 0) {
    String response = http.getString();
    Serial.printf("Server Response (%d): %s\n", httpCode, response.c_str());
  } else {
    Serial.printf("HTTP POST Error: %s\n", http.errorToString(httpCode).c_str());
  }
  http.end();
}

// ================= READ RS485 SENSOR =================
void readSensor() {
  uint8_t req[8];
  req[0] = SLAVE;
  req[1] = 0x03;
  req[2] = 0x00; req[3] = 0x00;
  req[4] = 0x00; req[5] = 0x07;
  uint16_t crc = crc16(req, 6);
  req[6] = crc & 0xFF;
  req[7] = crc >> 8;

  digitalWrite(RS485_DE, HIGH);
  delayMicroseconds(50);
  RS485.write(req, 8);
  RS485.flush();
  digitalWrite(RS485_DE, LOW);

  uint8_t resp[19];
  uint32_t start = millis();
  int idx = 0;
  while (idx < 19 && (millis() - start) < 1000) {
    if (RS485.available()) resp[idx++] = RS485.read();
  }

  if (idx < 19) {
    Serial.printf("Short/no response (%d bytes)\n", idx);
    g_valid = false;
    updateDisplay();
    return;
  }

  // FIXED: both lines below had a stray emoji character where a plain
  // "8" should be - almost certainly from a text editor auto-converting
  // a ":8)" style emoticon. This would not have compiled as originally pasted.
  uint16_t rc = crc16(resp, 17);
  if ((rc & 0xFF) != resp[17] || (rc >> 8) != resp[18]) {
    Serial.println("CRC error");
    g_valid = false;
    updateDisplay();
    return;
  }

  uint16_t regs[7];
  for (int i = 0; i < 7; i++) {
    regs[i] = (resp[3 + (i * 2)] << 8) | resp[4 + (i * 2)];
  }

  g_moisture = regs[0] / 10.0;
  g_temp = (regs[1] > 32767) ? (regs[1] - 65536) / 10.0 : regs[1] / 10.0;
  g_ec = regs[2];
  g_ph = regs[3] / 10.0;
  g_n = regs[4];
  g_p = regs[5];
  g_k = regs[6];
  g_valid = true;

  Serial.printf("Moist: %.1f%% | Temp: %.1fC | EC: %u | pH: %.1f | N: %u | P: %u | K: %u\n",
                g_moisture, g_temp, g_ec, g_ph, g_n, g_p, g_k);

  updateDisplay();
  postReadingToBackend();
}

// ================= MAIN LOOP =================
void loop() {
  readSensor();
  delay(10000); // Sample and post every 10 seconds
}
