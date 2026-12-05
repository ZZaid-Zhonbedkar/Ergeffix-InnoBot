#include <Arduino.h>
#include <ArduinoOTA.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WebServer.h>
#include <WiFi.h>
#include "esp_camera.h"

#include "CameraConfig.h"

#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

WebServer server(80);
unsigned long captureDueMs = 0;
unsigned long captureIntervalMs = 15000;
bool captureNow = false;
String captureArea = "house/estate area";
String captureCategory = "objects";
String captureLighting = "unspecified";

bool connectCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_SVGA;
  config.jpeg_quality = 12;
  config.fb_count = 2;
  config.grab_mode = CAMERA_GRAB_LATEST;

  esp_err_t result = esp_camera_init(&config);
  if (result != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", result);
    return false;
  }

  sensor_t *sensor = esp_camera_sensor_get();
  sensor->set_whitebal(sensor, 1);
  sensor->set_exposure_ctrl(sensor, 1);
  sensor->set_gain_ctrl(sensor, 1);
  sensor->set_brightness(sensor, 0);
  return true;
}

bool uploadImage(camera_fb_t *frame) {
  if (!WiFi.isConnected()) return false;

  HTTPClient http;
  String url = String("http://") + BACKEND_HOST + ":" + BACKEND_PORT
             + "/api/camera/" + CAMERA_ID + "/upload";
  http.begin(url);
  http.setTimeout(10000);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-Camera-Id", CAMERA_ID);
  http.addHeader("X-Capture-Area", captureArea);
  http.addHeader("X-Capture-Category", captureCategory);
  http.addHeader("X-Capture-Lighting", captureLighting);

  int status = http.POST(frame->buf, frame->len);
  http.end();
  Serial.printf("Image upload status: %d, bytes: %u\n", status, frame->len);
  return status >= 200 && status < 300;
}

void pollBackendCommand() {
  if (!WiFi.isConnected()) return;

  HTTPClient http;
  String url = String("http://") + BACKEND_HOST + ":" + BACKEND_PORT
             + "/api/camera/" + CAMERA_ID + "/command";
  http.begin(url);
  http.setTimeout(3000);
  int status = http.GET();
  if (status == 200) {
    JsonDocument command;
    DeserializationError error = deserializeJson(command, http.getStream());
    if (!error) {
      captureNow = captureNow || command["capture_now"] | false;
      captureIntervalMs = command["interval_ms"] | captureIntervalMs;
      captureIntervalMs = constrain(captureIntervalMs, 1000UL, 3600000UL);
      if (command["area"].is<const char *>()) captureArea = command["area"].as<const char *>();
      if (command["category"].is<const char *>()) captureCategory = command["category"].as<const char *>();
      if (command["lighting"].is<const char *>()) captureLighting = command["lighting"].as<const char *>();
    }
  }
  http.end();
}

void handleControl() {
  if (server.method() == HTTP_POST) {
    JsonDocument command;
    DeserializationError error = deserializeJson(command, server.arg("plain"));
    if (error) {
      server.send(400, "application/json", "{\"error\":\"invalid JSON\"}");
      return;
    }
    captureNow = command["capture_now"] | captureNow;
    captureIntervalMs = command["interval_ms"] | captureIntervalMs;
    captureIntervalMs = constrain(captureIntervalMs, 1000UL, 3600000UL);
    if (command["area"].is<const char *>()) captureArea = command["area"].as<const char *>();
    if (command["category"].is<const char *>()) captureCategory = command["category"].as<const char *>();
    if (command["lighting"].is<const char *>()) captureLighting = command["lighting"].as<const char *>();
  }

  JsonDocument status;
  status["camera_id"] = CAMERA_ID;
  status["capture_now"] = captureNow;
  status["interval_ms"] = captureIntervalMs;
  status["area"] = captureArea;
  status["category"] = captureCategory;
  status["lighting"] = captureLighting;
  String body;
  serializeJson(status, body);
  server.send(200, "application/json", body);
}

void handleCapture() {
  camera_fb_t *frame = esp_camera_fb_get();
  if (!frame) {
    server.send(500, "text/plain", "Camera capture failed");
    return;
  }
  server.sendHeader("Cache-Control", "no-store");
  WiFiClient &client = server.client();
  client.printf("HTTP/1.1 200 OK\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", frame->len);
  client.write(frame->buf, frame->len);
  esp_camera_fb_return(frame);
}

void handleStream() {
  WiFiClient client = server.client();
  client.printf("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n");
  while (client.connected()) {
    camera_fb_t *frame = esp_camera_fb_get();
    if (!frame) continue;
    client.printf("--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", frame->len);
    client.write(frame->buf, frame->len);
    client.print("\r\n");
    esp_camera_fb_return(frame);
    delay(50);
  }
}

void setup() {
  Serial.begin(115200);
  connectCamera();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) delay(200);

  ArduinoOTA.setHostname(OTA_HOSTNAME);
  ArduinoOTA.setPassword(OTA_PASSWORD);
  ArduinoOTA.begin();

  server.on("/", HTTP_GET, []() {
    server.send(200, "text/html", "<h1>Ergeffix ESP32-CAM</h1><img src='/capture' style='max-width:100%'>");
  });
  server.on("/capture", HTTP_GET, handleCapture);
  server.on("/stream", HTTP_GET, handleStream);
  server.on("/api/control", HTTP_GET, handleControl);
  server.on("/api/control", HTTP_POST, handleControl);
  server.begin();

  captureDueMs = millis() + captureIntervalMs;
  Serial.printf("Camera ready. IP=%s OTA=%s.local\n", WiFi.localIP().toString().c_str(), OTA_HOSTNAME);
}

unsigned long lastCommandPollMs = 0;

void loop() {
  ArduinoOTA.handle();
  server.handleClient();

  unsigned long now = millis();
  if (now - lastCommandPollMs >= 3000) {
    lastCommandPollMs = now;
    pollBackendCommand();
  }

  if (captureNow || now >= captureDueMs) {
    captureNow = false;
    captureDueMs = now + captureIntervalMs;
    camera_fb_t *frame = esp_camera_fb_get();
    if (frame) {
      uploadImage(frame);
      esp_camera_fb_return(frame);
    }
  }
}
