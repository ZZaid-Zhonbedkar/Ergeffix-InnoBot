#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <SD.h>

#include "Esp32SerialLink.h"
#include "TelemetryStore.h"
#include "Esp32Sensors.h"
#include "SdCsvLogger.h"

// ============================================================
// ERGEFFIX ESP32 MAIN
// Wi-Fi + HTTP API + Uno UART + DHT11 + LDR + SD CSV logs
// ============================================================

static const char* WIFI_SSID = "Ergeffix-Robot";
static const char* WIFI_PASSWORD = "Ergeffix123";

// Movement remains conservative; the Uno independently enforces all safety gates.
static constexpr bool MOTOR_MOVEMENT_ENABLED = true;
static constexpr unsigned long COMMAND_TIMEOUT_MS = 450;
static constexpr int MANUAL_SPEED = 180;

WebServer server(80);
Esp32SerialLink unoLink;
TelemetryStore telemetryStore;
Esp32Sensors environmentalSensors;
SdCsvLogger sdLogger;

String lastControlCommand = "STOP";
String lastControlResult = "INITIALIZED";

unsigned long lastControlMs = 0;
bool controlCommandActive = false;

// ------------------------------------------------------------
// Forward declarations
// ------------------------------------------------------------

bool receiveUnoTelemetry(const String& jsonLine);
bool forwardCommandToUno(const String& direction);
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

// ------------------------------------------------------------
// UART telemetry
// ------------------------------------------------------------

bool receiveUnoTelemetry(const String& jsonLine)
{
    return telemetryStore.updateFromJson(jsonLine);
}

// ------------------------------------------------------------
// Commands: manual and autonomous mode requests
// ------------------------------------------------------------

void stopRobot()
{
    unoLink.sendStop();
    controlCommandActive = false;
    lastControlCommand = "STOP";
    lastControlResult = "STOP_SENT";
}

bool forwardCommandToUno(const String& direction)
{
    if (direction == "stop")
    {
        stopRobot();
        return true;
    }

    if (direction != "forward" &&
        direction != "backward" &&
        direction != "left" &&
        direction != "right")
    {
        lastControlResult = "REJECTED_UNKNOWN_COMMAND";
        return false;
    }

    if (!MOTOR_MOVEMENT_ENABLED)
    {
        unoLink.sendStop();
        controlCommandActive = false;
        lastControlResult = "REJECTED_MOTOR_MOVEMENT_DISABLED";
        return false;
    }

    int leftSpeed = 0;
    int rightSpeed = 0;
    if (direction == "forward") { leftSpeed = MANUAL_SPEED; rightSpeed = MANUAL_SPEED; }
    else if (direction == "backward") { leftSpeed = -MANUAL_SPEED; rightSpeed = -MANUAL_SPEED; }
    else if (direction == "left") { leftSpeed = -MANUAL_SPEED; rightSpeed = MANUAL_SPEED; }
    else if (direction == "right") { leftSpeed = MANUAL_SPEED; rightSpeed = -MANUAL_SPEED; }

    // A manual request always leaves autonomous mode first.
    if (!unoLink.sendMode(false))
    {
        controlCommandActive = false;
        lastControlResult = unoLink.lastStatus();
        return false;
    }

    if (!unoLink.sendDrive(leftSpeed, rightSpeed))
    {
        controlCommandActive = false;
        lastControlResult = unoLink.lastStatus();
        return false;
    }

    controlCommandActive = true;
    lastControlMs = millis();
    lastControlCommand = direction;
    lastControlResult = "DRIVE_COMMAND_SENT_AWAITING_UNO_ACK";
    return true;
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

    json += ",\"uno_heartbeat_alive\":";
    json += unoLink.heartbeatAlive() ? "true" : "false";

    json += ",\"uno_status\":\"";
    json += unoLink.lastStatus();
    json += "\"";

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
body {
    font-family: system-ui, sans-serif;
    background: #10151e;
    color: #edf2fa;
    margin: 0;
    padding: 20px;
}
main { max-width: 800px; margin: auto; }
.panel {
    background: #1b2432;
    padding: 16px;
    border-radius: 12px;
    margin: 12px 0;
}
.grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
}
button {
    padding: 14px;
    border: 0;
    border-radius: 9px;
    font-size: 16px;
    cursor: pointer;
}
.drive { background: #b9d8ff; }
.stop { background: #f0b8b8; }
small, .muted { color: #aab8cb; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
a { color: #b9d8ff; }
</style>
</head>
<body>
<main>
<h1>Ergeffix Robot</h1>
<p class="muted">ESP32 local dashboard</p>

<div class="panel">
<h2>System</h2>
<p id="connection">Connecting...</p>
<p>Motor movement: <strong id="motorMode">Safety-gated</strong></p>
<p id="sdStatus">Checking SD logging...</p>
</div>

<div class="panel">
<h2>Environmental sensors</h2>
<p>Temperature: <strong id="temp">--</strong></p>
<p>Humidity: <strong id="humidity">--</strong></p>
<p>LDR ADC: <strong id="ldr">--</strong></p>
<p>Normalized ADC: <strong id="light">--</strong></p>
</div>

<div class="panel">
<h2>CSV log downloads</h2>
<p><a href="/api/logs/environment.csv">Download environment.csv</a></p>
<p><a href="/api/logs/robot.csv">Download robot.csv</a></p>
<p><a href="/api/logs/status">View logging status JSON</a></p>
</div>

<div class="panel">
<h2>Remote controls (press and hold)</h2>
<div class="grid">
<button class="drive" data-direction="forward">Forward</button>
<button class="drive" data-direction="backward">Backward</button>
<button class="drive" data-direction="left">Left</button>
<button class="drive" data-direction="right">Right</button>
<button class="stop" id="stopButton" style="grid-column:1/-1">STOP</button>
</div>
<p><button id="manualMode">Manual mode</button> <button id="lineMode">Autonomous line mode</button></p>
<p id="controlResult">Hold a direction button to request motion; release to stop.</p>
</div>

<div class="panel">
<h2>Robot telemetry</h2>
<pre id="telemetry">Waiting for telemetry...</pre>
</div>

<div class="panel">
<h2>System status</h2>
<pre id="status">Loading...</pre>
</div>
</main>

<script>
async function api(path) {
    const response = await fetch(path, {cache: 'no-store'});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return response.json();
}

let heldDirection = null;
let driveTimer = null;
async function control(direction) {
    try {
        const response = await fetch('/api/control?direction=' + encodeURIComponent(direction), {method:'POST'});
        const result = await response.json();
        document.getElementById('controlResult').textContent = JSON.stringify(result);
        if (!response.ok) stopHeldDrive();
    } catch (e) {
        document.getElementById('controlResult').textContent = 'Request failed: ' + e.message;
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
        }, 120);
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
        document.getElementById('controlResult').textContent = JSON.stringify(await response.json());
    } catch (e) { document.getElementById('controlResult').textContent = e.message; }
}
document.getElementById('manualMode').addEventListener('click', () => setMode('manual'));
document.getElementById('lineMode').addEventListener('click', () => setMode('line'));

async function refresh() {
    try {
        const status = await api('/api/status');
        const env = await api('/api/environment');
        const telemetry = await api('/api/telemetry');
        const sd = await api('/api/logs/status');

        document.getElementById('connection').textContent =
            'ESP32 reachable; Uno heartbeat: ' +
            (status.uno_heartbeat_alive ? 'OK' : 'not received');

        document.getElementById('sdStatus').textContent =
            sd.ready ? 'SD logger ready' :
            'SD logger unavailable: ' + sd.error;

        document.getElementById('temp').textContent =
            env.temperature_valid ? env.temperature_c + ' °C' : 'Unavailable';

        document.getElementById('humidity').textContent =
            env.humidity_valid ? env.humidity_percent + ' %' : 'Unavailable';

        document.getElementById('ldr').textContent = env.ldr_raw;
        document.getElementById('light').textContent =
            env.ldr_adc_percent + ' % ADC';

        document.getElementById('telemetry').textContent =
            JSON.stringify(telemetry, null, 2);

        document.getElementById('status').textContent =
            JSON.stringify(status, null, 2);
    } catch (e) {
        document.getElementById('connection').textContent =
            'API error: ' + e.message;
    }
}

refresh();
setInterval(refresh, 2000);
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

    const bool accepted = forwardCommandToUno(direction);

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

    unoLink.sendStop();
    controlCommandActive = false;

    const bool autonomous = (mode == "line");
    const bool sent = unoLink.sendMode(autonomous);
    lastControlCommand = autonomous ? "MODE_LINE" : "MODE_MANUAL";
    lastControlResult = sent ? "MODE_COMMAND_SENT_AWAITING_UNO_ACK" : unoLink.lastStatus();

    String json = "{\"ok\":";
    json += sent ? "true" : "false";
    json += ",\"mode\":\"" + mode + "\",\"result\":\"" + lastControlResult + "\"}";
    server.send(sent ? 200 : 503, "application/json", json);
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

    environmentalSensors.begin();

    unoLink.setTelemetryCallback(receiveUnoTelemetry);
    unoLink.begin();
    unoLink.sendStop();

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

    unoLink.update();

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

    delay(2);
}
