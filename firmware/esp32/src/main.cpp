#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <SD.h>
#include <esp_system.h>

#include "TelemetryStore.h"
#include "Esp32Sensors.h"
#include "SdCsvLogger.h"
#include "MotorDriver.h"
#include "LineSensors.h"
#include "UltrasonicSensor.h"
#include "ObstacleDetector.h"
#include "RobotSafety.h"

// ============================================================
// ERGEFFIX ESP32 MAIN
// Wi-Fi + HTTP API + direct motor/sensor control + SD CSV logs
// ============================================================

static const char* WIFI_SSID = "Ergeffix-Robot";
static const char* WIFI_PASSWORD = "ESPSUCKS";

static constexpr bool MOTOR_MOVEMENT_ENABLED = true;
static constexpr unsigned long COMMAND_TIMEOUT_MS = 450;
static constexpr int MANUAL_SPEED = 180;
static constexpr unsigned long SENSOR_REPORT_INTERVAL_MS = 500;
static constexpr unsigned long OBSTACLE_CHECK_INTERVAL_MS = 100;
static constexpr unsigned long LINE_CONTROL_INTERVAL_MS = 25;
static constexpr int LINE_BASE_SPEED = 85;
static constexpr int LINE_CORRECTION = 45;
static constexpr int LINE_THRESHOLD = 2050;
static constexpr bool LINE_DARK_IS_LOW = true;

WebServer server(80);
TelemetryStore telemetryStore;
Esp32Sensors environmentalSensors;
SdCsvLogger sdLogger;
MotorDriver motors;
LineSensors lineSensors;
UltrasonicSensor ultrasonic;
ObstacleDetector obstacleDetector;
RobotSafety robotSafety;

String lastControlCommand = "STOP";
String lastControlResult = "INITIALIZED";

unsigned long lastControlMs = 0;
bool controlCommandActive = false;
bool autonomousLineMode = false;
bool robotMoving = false;
unsigned long lastSensorReportMs = 0;
unsigned long lastObstacleCheckMs = 0;
unsigned long lastDistanceMeasurementMs = 0;
unsigned long lastLineControlMs = 0;
float latestDistanceCm = -1.0f;
ObstacleState latestObstacleState = ObstacleState::INVALID;

// ------------------------------------------------------------
// Forward declarations
// ------------------------------------------------------------

void stopRobot();

String makeEnvironmentJson();
String makeStatusJson();

void handleRoot();
void handleStatus();
void handleTelemetry();
void handleEnvironment();
void handleControl();
void handleMode();
void handleLogStatus();
void handleEnvironmentCsv();
void handleRobotCsv();
void handleNotFound();
void handleSerialCommands();
void printSerialSensorReport();

// ------------------------------------------------------------
// Commands: manual and autonomous mode requests
// ------------------------------------------------------------

void stopRobot()
{
    motors.stop();
    robotMoving = false;
    autonomousLineMode = false;
    controlCommandActive = false;
    lastControlCommand = "STOP";
    lastControlResult = "STOP_SENT";
}

bool forwardCommandToEsp32(const String& direction)
{
    if (direction == "stop")
    {
        stopRobot();
        return true;
    }

    if (direction != "forward" && direction != "backward" &&
        direction != "left" && direction != "right")
    {
        lastControlResult = "REJECTED_UNKNOWN_COMMAND";
        return false;
    }

    if (!MOTOR_MOVEMENT_ENABLED)
    {
        stopRobot();
        lastControlResult = "REJECTED_MOTOR_MOVEMENT_DISABLED";
        return false;
    }

    autonomousLineMode = false;

    int leftSpeed = 0;
    int rightSpeed = 0;
    if (direction == "forward") { leftSpeed = MANUAL_SPEED; rightSpeed = MANUAL_SPEED; }
    else if (direction == "backward") { leftSpeed = -MANUAL_SPEED; rightSpeed = -MANUAL_SPEED; }
    else if (direction == "left") { leftSpeed = -MANUAL_SPEED; rightSpeed = MANUAL_SPEED; }
    else if (direction == "right") { leftSpeed = MANUAL_SPEED; rightSpeed = -MANUAL_SPEED; }

    if (!robotSafety.permitsManualMotion(true, leftSpeed, rightSpeed))
    {
        stopRobot();
        lastControlResult = "REJECTED_SAFETY";
        return false;
    }

    motors.setLeftMotor(leftSpeed);
    motors.setRightMotor(rightSpeed);
    robotMoving = true;
    controlCommandActive = true;
    lastControlMs = millis();
    lastControlCommand = direction;
    lastControlResult = "DRIVE_COMMAND_ACCEPTED";
    return true;
}

void updateObstacleSensor()
{
    const unsigned long now = millis();
    if (now - lastObstacleCheckMs < OBSTACLE_CHECK_INTERVAL_MS)
        return;

    lastObstacleCheckMs = now;
    latestDistanceCm = ultrasonic.readDistanceCm();
    lastDistanceMeasurementMs = millis();
    latestObstacleState = obstacleDetector.evaluate(latestDistanceCm);

    if (robotMoving && latestObstacleState != ObstacleState::CLEAR)
    {
        stopRobot();
        lastControlResult = "STOPPED_OBSTACLE_OR_INVALID_READING";
    }
}

void updateLineFollower()
{
    if (!autonomousLineMode)
        return;

    const unsigned long now = millis();
    if (now - lastLineControlMs < LINE_CONTROL_INTERVAL_MS)
        return;
    lastLineControlMs = now;

    const unsigned long distanceAgeMs = now - lastDistanceMeasurementMs;
    if (latestObstacleState != ObstacleState::CLEAR || distanceAgeMs > 300)
    {
        motors.stop();
        robotMoving = false;
        return;
    }

    const LineSensorReading reading = lineSensors.read();
    const bool leftOnLine = LINE_DARK_IS_LOW
        ? reading.left < LINE_THRESHOLD : reading.left > LINE_THRESHOLD;
    const bool centerOnLine = LINE_DARK_IS_LOW
        ? reading.center < LINE_THRESHOLD : reading.center > LINE_THRESHOLD;
    const bool rightOnLine = LINE_DARK_IS_LOW
        ? reading.right < LINE_THRESHOLD : reading.right > LINE_THRESHOLD;

    int leftSpeed = 0;
    int rightSpeed = 0;

    if (centerOnLine && !leftOnLine && !rightOnLine)
    {
        leftSpeed = LINE_BASE_SPEED;
        rightSpeed = LINE_BASE_SPEED;
    }
    else if (leftOnLine && !rightOnLine)
    {
        leftSpeed = LINE_BASE_SPEED - LINE_CORRECTION;
        rightSpeed = LINE_BASE_SPEED;
    }
    else if (rightOnLine && !leftOnLine)
    {
        leftSpeed = LINE_BASE_SPEED;
        rightSpeed = LINE_BASE_SPEED - LINE_CORRECTION;
    }
    else if (leftOnLine && centerOnLine && !rightOnLine)
    {
        leftSpeed = LINE_BASE_SPEED - (LINE_CORRECTION / 2);
        rightSpeed = LINE_BASE_SPEED;
    }
    else if (rightOnLine && centerOnLine && !leftOnLine)
    {
        leftSpeed = LINE_BASE_SPEED;
        rightSpeed = LINE_BASE_SPEED - (LINE_CORRECTION / 2);
    }
    else
    {
        motors.stop();
        robotMoving = false;
        return;
    }

    if (robotSafety.permitsMotion(latestObstacleState, distanceAgeMs,
                                  true, leftSpeed, rightSpeed))
    {
        motors.setLeftMotor(leftSpeed);
        motors.setRightMotor(rightSpeed);
        robotMoving = true;
    }
    else
    {
        motors.stop();
        robotMoving = false;
    }
}

void updateRobotTelemetry()
{
    const LineSensorReading lines = lineSensors.read();
    const unsigned long age = lastDistanceMeasurementMs == 0
        ? 0 : millis() - lastDistanceMeasurementMs;

    telemetryStore.updateLocal(
        millis(),
        lines.left,
        lines.center,
        lines.right,
        latestDistanceCm,
        age,
        String(obstacleDetector.stateName(latestObstacleState)),
        true,
        robotMoving
    );
}

void printSerialSensorReport()
{
    static unsigned long lastReportMs = 0;
    const unsigned long now = millis();
    if (now - lastReportMs < SENSOR_REPORT_INTERVAL_MS)
        return;
    lastReportMs = now;

    const EnvironmentalReading& environment = environmentalSensors.reading();
    const TelemetrySnapshot& robot = telemetryStore.snapshot();

    Serial.printf("\033[1;96m[%8lu ms]\033[0m ", now);
    Serial.print("\033[1;97mSENSORS\033[0m ");

    Serial.print("\033[1;36mLINE\033[0m L:");
    Serial.print(robot.lineLeft);
    Serial.print(" C:");
    Serial.print(robot.lineCenter);
    Serial.print(" R:");
    Serial.print(robot.lineRight);

    Serial.print("  \033[1;36mDIST\033[0m ");
    if (latestDistanceCm >= 0.0f)
        Serial.printf("\033[1;92m%.1f cm\033[0m", latestDistanceCm);
    else
        Serial.print("\033[1;91mINVALID\033[0m");

    const bool obstacleClear = latestObstacleState == ObstacleState::CLEAR;
    Serial.print("  \033[1;36mOBSTACLE\033[0m ");
    Serial.print(obstacleClear ? "\033[1;92m" : "\033[1;93m");
    Serial.print(obstacleDetector.stateName(latestObstacleState));
    Serial.print("\033[0m");

    Serial.print("  \033[1;36mENV\033[0m T:");
    if (environment.temperatureValid)
        Serial.printf("\033[1;92m%.1fC\033[0m", environment.temperatureC);
    else
        Serial.print("\033[1;91m--\033[0m");

    Serial.print(" H:");
    if (environment.humidityValid)
        Serial.printf("\033[1;92m%.1f%%\033[0m", environment.humidityPercent);
    else
        Serial.print("\033[1;91m--\033[0m");

    Serial.printf(" LDR:%d", environment.ldrRaw);
    Serial.print("  \033[1;36mDRIVE\033[0m ");
    Serial.print(robotMoving ? "\033[1;92mMOVING\033[0m" : "\033[1;90mSTOPPED\033[0m");

    Serial.print("  \033[1;36mCSV\033[0m ");
    if (sdLogger.isReady())
        Serial.print("\033[1;92mSD ACTIVE\033[0m");
    else
    {
        Serial.print("\033[1;91mOFFLINE: ");
        Serial.print(sdLogger.lastError());
        Serial.print("\033[0m");
    }
    Serial.println();
}

// ------------------------------------------------------------
// Environmental JSON
// ------------------------------------------------------------

String makeEnvironmentJson()
{
    const EnvironmentalReading& r =
        environmentalSensors.reading();

    String json;
    json.reserve(300);

    json = "{";
    json += "\"source\":\"esp32_sensor_module\"";

    json += ",\"available\":";
    json += (r.temperatureValid || r.humidityValid)
        ? "true" : "false";

    json += ",\"temperature_valid\":";
    json += r.temperatureValid ? "true" : "false";

    json += ",\"humidity_valid\":";
    json += r.humidityValid ? "true" : "false";

    json += ",\"temperature_c\":";
    json += r.temperatureValid
        ? String(r.temperatureC, 1) : "null";

    json += ",\"humidity_percent\":";
    json += r.humidityValid
        ? String(r.humidityPercent, 1) : "null";

    json += ",\"ldr_raw\":";
    json += String(r.ldrRaw);

    json += ",\"ldr_adc_percent\":";
    json += String(r.ldrAdcPercent, 1);

    json += ",\"sampled_at_ms\":";
    json += String(r.sampledAtMs);

    json += "}";
    return json;
}

// ------------------------------------------------------------
// Overall status JSON
// ------------------------------------------------------------

String makeStatusJson()
{
    String json;
    json.reserve(900);

    json = "{";
    json += "\"device\":\"Ergeffix ESP32\"";
    json += ",\"data_source\":\"hardware_firmware\"";

    json += ",\"wifi_ap\":true";
    json += ",\"wifi_ssid\":\"";
    json += WIFI_SSID;
    json += "\"";

    json += ",\"ip\":\"";
    json += WiFi.softAPIP().toString();
    json += "\"";

    json += ",\"uptime_ms\":";
    json += String(millis());

    json += ",\"controller_alive\":true";
    json += ",\"controller_status\":\"SINGLE_ESP32_CONTROLLER\"";

    json += ",\"motor_movement_enabled\":";
    json += MOTOR_MOVEMENT_ENABLED ? "true" : "false";

    json += ",\"sd_ready\":";
    json += sdLogger.isReady() ? "true" : "false";

    json += ",\"last_control_command\":\"";
    json += lastControlCommand;
    json += "\"";

    json += ",\"last_control_result\":\"";
    json += lastControlResult;
    json += "\"";

    json += ",\"telemetry\":";
    json += telemetryStore.toJson();

    json += ",\"environment\":";
    json += makeEnvironmentJson();

    json += "}";

    return json;
}

// ------------------------------------------------------------
// Web dashboard
// ------------------------------------------------------------

void handleRoot()
{
    const char page[] PROGMEM = R"HTML(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ergeffix Robot</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; min-height: 100vh; display: grid; place-items: center;
    padding: 24px; color: #eef4ff; background: #0b1220;
    font-family: system-ui, sans-serif; }
main { width: min(100%, 440px); }
.controller { padding: 24px; border: 1px solid #293750; border-radius: 20px;
    background: linear-gradient(160deg, #17243a, #111a2b);
    box-shadow: 0 24px 70px #0007; }
header { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
h1 { margin: 0; font-size: 1.4rem; letter-spacing: .01em; }
.subtitle { margin: 6px 0 22px; color: #93a6c4; font-size: .9rem; }
.link { color: #95a8c6; font-size: .78rem; white-space: nowrap; }
.link::before { content: ''; display: inline-block; width: 8px; height: 8px;
    margin-right: 7px; border-radius: 50%; background: #64748b; }
.link.online::before { background: #44d49a; box-shadow: 0 0 10px #44d49a; }
.link.error::before { background: #fb7185; }
.pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
button { min-height: 64px; border: 1px solid #385072; border-radius: 14px;
    color: #eef4ff; background: #233651; font: 700 1rem system-ui, sans-serif;
    cursor: pointer; touch-action: none; user-select: none; }
button:hover { background: #2b4568; }
button:active { transform: scale(.97); background: #38618e; }
.empty { visibility: hidden; }
.stop { grid-column: 1 / -1; min-height: 52px; border-color: #9c3e54;
    background: #632c3c; letter-spacing: .08em; }
.stop:hover { background: #7a3549; }
.modes { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 16px; }
.modes button { min-height: 48px; font-size: .88rem; }
.result { min-height: 22px; margin: 16px 0 0; color: #a9bad3; font-size: .85rem; text-align: center; }
@media (max-width: 420px) { body { padding: 14px; } .controller { padding: 18px; } }
</style>
</head>
<body>
<main>
<section class="controller" aria-label="Robot controller">
<header><div><h1>Robot controller</h1><p class="subtitle">Press and hold a direction to drive</p></div>
<span class="link" id="connection" role="status">Ready</span></header>
<div class="pad" aria-label="Drive controls">
<button class="empty" tabindex="-1" aria-hidden="true"></button>
<button data-direction="forward" aria-label="Drive forward">▲</button>
<button class="empty" tabindex="-1" aria-hidden="true"></button>
<button data-direction="left" aria-label="Turn left">◀</button>
<button data-direction="backward" aria-label="Drive backward">▼</button>
<button data-direction="right" aria-label="Turn right">▶</button>
<button class="stop" id="stopButton">STOP</button>
</div>
<div class="modes"><button id="manualMode">Manual</button><button id="lineMode">Line follow</button></div>
<p id="controlResult" class="result" aria-live="polite">Safety checks remain active on the robot.</p>
</section>
</main>

<script>
let heldDirection = null;
let driveTimer = null;
const connection = document.getElementById('connection');
const resultLabel = document.getElementById('controlResult');
async function control(direction) {
    try {
        const response = await fetch('/api/control?direction=' + encodeURIComponent(direction), {method:'POST'});
        const result = await response.json();
        connection.textContent = 'Connected';
        connection.className = 'link online';
        resultLabel.textContent = result.ok ? direction.toUpperCase() + ' command accepted' : result.result;
        if (!response.ok && heldDirection) stopHeldDrive();
    } catch (e) {
        connection.textContent = 'Connection issue';
        connection.className = 'link error';
        resultLabel.textContent = 'Control request failed';
        stopHeldDrive();
    }
}
function stopHeldDrive() {
    heldDirection = null;
    if (driveTimer) clearInterval(driveTimer);
    driveTimer = null;
    fetch('/api/control?direction=stop', {method:'POST'}).catch(()=>{});
}
document.querySelectorAll('[data-direction]').forEach(button => {
    const direction = button.dataset.direction;
    button.addEventListener('pointerdown', event => {
        event.preventDefault();
        if (heldDirection) stopHeldDrive();
        heldDirection = direction;
        control(direction);
        driveTimer = setInterval(() => {
            if (heldDirection === direction) control(direction);
        }, 200);
    });
    ['pointerup','pointercancel','pointerleave'].forEach(name =>
        button.addEventListener(name, () => { if (heldDirection === direction) stopHeldDrive(); })
    );
});
document.getElementById('stopButton').addEventListener('click', stopHeldDrive);
async function setMode(mode) {
    stopHeldDrive();
    try {
        const response = await fetch('/api/mode?mode=' + mode, {method:'POST'});
        const result = await response.json();
        connection.textContent = 'Connected';
        connection.className = 'link online';
        resultLabel.textContent = response.ok ? (mode === 'line' ? 'Line follow enabled' : 'Manual mode enabled') : result.result;
    } catch (e) {
        connection.textContent = 'Connection issue';
        connection.className = 'link error';
        resultLabel.textContent = 'Mode request failed';
    }
}
document.getElementById('manualMode').addEventListener('click', () => setMode('manual'));
document.getElementById('lineMode').addEventListener('click', () => setMode('line'));
</script>
</body>
</html>
)HTML";

    server.send(200, "text/html; charset=utf-8", page);
}

// ------------------------------------------------------------
// API handlers
// ------------------------------------------------------------

void handleStatus()
{
    server.send(200, "application/json", makeStatusJson());
}

void handleTelemetry()
{
    server.send(
        200,
        "application/json",
        telemetryStore.toJson()
    );
}

void handleEnvironment()
{
    server.send(
        200,
        "application/json",
        makeEnvironmentJson()
    );
}

void handleControl()
{
    String direction = server.arg("direction");
    direction.trim();
    direction.toLowerCase();

    if (direction.length() == 0)
    {
        server.send(
            400, "application/json",
            "{\"ok\":false,\"result\":\"MISSING_DIRECTION\"}"
        );
        return;
    }

    if (direction != "forward" &&
        direction != "backward" &&
        direction != "left" &&
        direction != "right" &&
        direction != "stop")
    {
        server.send(
            400, "application/json",
            "{\"ok\":false,\"result\":\"INVALID_DIRECTION\"}"
        );
        return;
    }

    const bool accepted = forwardCommandToEsp32(direction);

    String json = "{\"ok\":";
    json += accepted ? "true" : "false";
    json += ",\"direction\":\"";
    json += direction;
    json += "\",\"result\":\"";
    json += lastControlResult;
    json += "\",\"motor_movement_enabled\":";
    json += MOTOR_MOVEMENT_ENABLED ? "true}" : "false}";

    server.send(
        accepted ? 200 : 423,
        "application/json",
        json
    );
}

void handleMode()
{
    String mode = server.arg("mode");
    mode.trim();
    mode.toLowerCase();

    if (mode != "manual" && mode != "line")
    {
        server.send(400, "application/json", "{\"ok\":false,\"result\":\"INVALID_MODE\"}");
        return;
    }

    stopRobot();
    autonomousLineMode = (mode == "line");
    lastControlCommand = autonomousLineMode ? "MODE_LINE" : "MODE_MANUAL";
    lastControlResult = "MODE_ACCEPTED_DIRECT_ESP32";

    String json = "{\"ok\":true,\"mode\":\"" + mode;
    json += "\",\"result\":\"" + lastControlResult + "\"}";
    server.send(200, "application/json", json);
}

void handleLogStatus()
{
    String json = "{\"ready\":";
    json += sdLogger.isReady() ? "true" : "false";
    json += ",\"error\":\"";
    json += sdLogger.lastError();
    json += "\"}";

    server.send(200, "application/json", json);
}

void handleEnvironmentCsv()
{
    if (!sdLogger.isReady())
    {
        server.send(
            503, "application/json",
            "{\"error\":\"SD_CARD_NOT_READY\"}"
        );
        return;
    }

    File file = SD.open(
        SdCsvLogger::ENVIRONMENT_FILE,
        FILE_READ
    );

    if (!file)
    {
        server.send(
            404, "application/json",
            "{\"error\":\"ENVIRONMENT_LOG_NOT_FOUND\"}"
        );
        return;
    }

    server.sendHeader(
        "Content-Disposition",
        "attachment; filename=\"environment.csv\""
    );
    server.streamFile(file, "text/csv");
    file.close();
}

void handleRobotCsv()
{
    if (!sdLogger.isReady())
    {
        server.send(
            503, "application/json",
            "{\"error\":\"SD_CARD_NOT_READY\"}"
        );
        return;
    }

    File file = SD.open(
        SdCsvLogger::ROBOT_FILE,
        FILE_READ
    );

    if (!file)
    {
        server.send(
            404, "application/json",
            "{\"error\":\"ROBOT_LOG_NOT_FOUND\"}"
        );
        return;
    }

    server.sendHeader(
        "Content-Disposition",
        "attachment; filename=\"robot.csv\""
    );
    server.streamFile(file, "text/csv");
    file.close();
}

void handleNotFound()
{
    server.send(
        404, "application/json",
        "{\"error\":\"NOT_FOUND\"}"
    );
}

// ------------------------------------------------------------
// Setup
// ------------------------------------------------------------

void setup()
{
    Serial.begin(115200);
    delay(200);

    Serial.println();
    Serial.println(F("Ergeffix ESP32 starting..."));
    Serial.printf("Reset reason: %d | Free heap: %lu bytes\n",
                  static_cast<int>(esp_reset_reason()),
                  static_cast<unsigned long>(ESP.getFreeHeap()));

    environmentalSensors.begin();
    motors.begin();
    motors.stop();
    lineSensors.begin();
    ultrasonic.begin();

    latestDistanceCm = -1.0f;
    latestObstacleState = ObstacleState::INVALID;
    lastDistanceMeasurementMs = 0;
    lastObstacleCheckMs = 0;
    lastSensorReportMs = millis();

    if (sdLogger.begin())
    {
        Serial.println(F("SD CSV logger ready."));
    }
    else
    {
        Serial.print(F("SD logger unavailable: "));
        Serial.println(sdLogger.lastError());
    }

    WiFi.mode(WIFI_AP);
    WiFi.setSleep(false);

    if (WiFi.softAP(WIFI_SSID, WIFI_PASSWORD))
    {
        Serial.print(F("Wi-Fi SSID: "));
        Serial.println(WIFI_SSID);
        Serial.print(F("Open: http://"));
        Serial.println(WiFi.softAPIP());
    }
    else
    {
        Serial.println(F("ERROR: Wi-Fi AP failed."));
    }

    server.on("/", HTTP_GET, handleRoot);
    server.on("/api/status", HTTP_GET, handleStatus);
    server.on("/api/telemetry", HTTP_GET, handleTelemetry);
    server.on("/api/environment", HTTP_GET, handleEnvironment);

    server.on("/api/control", HTTP_GET, handleControl);
    server.on("/api/control", HTTP_POST, handleControl);
    server.on("/api/mode", HTTP_POST, handleMode);

    server.on("/api/logs/status", HTTP_GET, handleLogStatus);
    server.on(
        "/api/logs/environment.csv",
        HTTP_GET,
        handleEnvironmentCsv
    );
    server.on(
        "/api/logs/robot.csv",
        HTTP_GET,
        handleRobotCsv
    );

    server.onNotFound(handleNotFound);
    server.begin();

    Serial.println(F("HTTP server started."));
    Serial.println(F("Motor movement: safety-gated; manual + line modes."));
}

// ------------------------------------------------------------
// Loop
// ------------------------------------------------------------

void loop()
{
    server.handleClient();

    environmentalSensors.update();

    sdLogger.update(
        environmentalSensors.reading(),
        telemetryStore.snapshot()
    );

    if (controlCommandActive &&
        millis() - lastControlMs >= COMMAND_TIMEOUT_MS)
    {
        stopRobot();
        lastControlResult = "STOPPED_COMMAND_TIMEOUT";
    }

    updateObstacleSensor();
    updateLineFollower();
    updateRobotTelemetry();
    printSerialSensorReport();

    handleSerialCommands();

    delay(2);
}

void handleSerialCommands()
{
    static String command;

    while (Serial.available() > 0)
    {
        const char incoming = static_cast<char>(Serial.read());

        if (incoming == '\r')
            continue;

        if (incoming != '\n')
        {
            if (command.length() < 31)
                command += incoming;
            else
                command = "";
            continue;
        }

        command.trim();
        command.toUpperCase();

        if (command == "LINES")
        {
            const LineSensorReading lines = lineSensors.read();
            Serial.printf("LINES left=%u center=%u right=%u\n",
                          lines.left, lines.center, lines.right);
        }
        else if (command == "DISTANCE")
        {
            Serial.printf("DISTANCE %.1f cm | OBSTACLE %s | AGE %lu ms\n",
                          latestDistanceCm,
                          obstacleDetector.stateName(latestObstacleState),
                          lastDistanceMeasurementMs == 0
                              ? 0UL
                              : millis() - lastDistanceMeasurementMs);
        }
        else if (command == "STATUS?")
        {
            Serial.printf("CONTROLLER=ESP32 MOVING=%s MODE=%s DISTANCE=%.1f cm OBSTACLE=%s\n",
                          robotMoving ? "YES" : "NO",
                          autonomousLineMode ? "LINE" : "MANUAL",
                          latestDistanceCm,
                          obstacleDetector.stateName(latestObstacleState));
        }
        else if (command == "STOP")
        {
            stopRobot();
            Serial.println("OK:STOP");
        }
        else if (command.length() > 0)
        {
            Serial.println("ERROR:UNKNOWN_COMMAND");
        }

        command = "";
    }
}
