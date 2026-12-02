#include <Arduino.h>
#include <SoftwareSerial.h>
#include <string.h>

#include "RobotPins.h"
#include "MotorDriver.h"
#include "SerialProtocol.h"
#include "LineSensors.h"
#include "UltrasonicSensor.h"
#include "ObstacleDetector.h"
#include "RobotSafety.h"
#include "RobotTelemetry.h"

// ==================================================
// MODULE INSTANCES
// ==================================================

MotorDriver motors;

SoftwareSerial esp32Serial(ESP32_RX_PIN, ESP32_TX_PIN);
SerialProtocol protocol(esp32Serial);

LineSensors lineSensors;
UltrasonicSensor ultrasonic;
ObstacleDetector obstacleDetector;
RobotSafety robotSafety;
RobotTelemetry telemetry;

// ==================================================
// CONFIGURATION
// ==================================================

constexpr unsigned long SENSOR_REPORT_INTERVAL_MS = 500;
constexpr unsigned long OBSTACLE_CHECK_INTERVAL_MS = 100;
constexpr unsigned long USB_COMMAND_TIMEOUT_MS = 100;
constexpr unsigned long LINE_CONTROL_INTERVAL_MS = 25;
constexpr int LINE_BASE_SPEED = 85;
constexpr int LINE_CORRECTION = 45;
constexpr int LINE_THRESHOLD = 500;
// Set false if the line sensor outputs a higher ADC value on dark tape.
constexpr bool LINE_DARK_IS_LOW = true;

// Motion is enabled only through the independent Uno safety gates.
constexpr bool MOTOR_MOVEMENT_ENABLED = true;

// ==================================================
// TIMING AND SENSOR STATE
// ==================================================

unsigned long lastSensorReportMs = 0;
unsigned long lastObstacleCheckMs = 0;
unsigned long lastDistanceMeasurementMs = 0;

char usbCommandBuffer[24];
size_t usbCommandLength = 0;
unsigned long lastUsbCharacterMs = 0;

float latestDistanceCm = -1.0f;
ObstacleState latestObstacleState = ObstacleState::INVALID;

bool robotMoving = false;
bool autonomousLineMode = false;
unsigned long lastLineControlMs = 0;

// ==================================================
// MOTOR SAFETY CALLBACKS
// ==================================================

void stopMotors()
{
    motors.stop();
    robotMoving = false;
    autonomousLineMode = false;
}

bool setOperatingMode(bool autonomous)
{
    stopMotors();
    autonomousLineMode = autonomous;
    lastLineControlMs = 0;
    return true;
}

bool driveMotorsSafely(int leftSpeed, int rightSpeed)
{
    // A stop request must always be allowed.
    if (leftSpeed == 0 && rightSpeed == 0)
    {
        stopMotors();
        return true;
    }

    // The Uno remains the final authority for motion permission.
    if (!MOTOR_MOVEMENT_ENABLED)
    {
        stopMotors();
        return false;
    }

    const unsigned long distanceAgeMs =
        millis() - lastDistanceMeasurementMs;

    const bool safeToMove = autonomousLineMode
        ? robotSafety.permitsMotion(
            latestObstacleState,
            distanceAgeMs,
            protocol.heartbeatAlive(),
            leftSpeed,
            rightSpeed)
        : robotSafety.permitsManualMotion(
            protocol.heartbeatAlive(),
            leftSpeed,
            rightSpeed);

    if (!safeToMove)
    {
        stopMotors();
        return false;
    }

    motors.setLeftMotor(leftSpeed);
    motors.setRightMotor(rightSpeed);

    robotMoving = true;
    return true;
}

// ==================================================
// SENSOR FUNCTIONS
// ==================================================

void reportLineSensors()
{
    const LineSensorReading reading = lineSensors.read();

    Serial.print(F("L:"));
    Serial.print(reading.left);

    Serial.print(F(" C:"));
    Serial.print(reading.center);

    Serial.print(F(" R:"));
    Serial.println(reading.right);
}

void updateObstacleSensor()
{
    const unsigned long now = millis();

    if (now - lastObstacleCheckMs < OBSTACLE_CHECK_INTERVAL_MS)
        return;

    lastObstacleCheckMs = now;

    latestDistanceCm = ultrasonic.readDistanceCm();
    lastDistanceMeasurementMs = millis();

    latestObstacleState =
        obstacleDetector.evaluate(latestDistanceCm);

    if (robotMoving &&
        latestObstacleState != ObstacleState::CLEAR)
    {
        stopMotors();

        Serial.println(
            F("SAFETY:STOP_OBSTACLE_OR_INVALID_READING")
        );
    }
}

void reportObstacleStatus()
{
    Serial.print(F("DISTANCE:"));

    if (latestDistanceCm < 0.0f)
    {
        Serial.print(F("INVALID"));
    }
    else
    {
        Serial.print(latestDistanceCm, 1);
        Serial.print(F(" cm"));
    }

    Serial.print(F(" | OBSTACLE:"));
    Serial.println(
        obstacleDetector.stateName(latestObstacleState)
    );

    Serial.print(F("DISTANCE_AGE_MS:"));
    Serial.println(millis() - lastDistanceMeasurementMs);
}

// ==================================================
// JSON TELEMETRY
// ==================================================

void reportTelemetry()
{
    const LineSensorReading lines = lineSensors.read();

    RobotTelemetryData data;

    data.uptimeMs = millis();

    data.lineLeft = lines.left;
    data.lineCenter = lines.center;
    data.lineRight = lines.right;

    data.distanceCm = latestDistanceCm;
    data.distanceAgeMs =
        millis() - lastDistanceMeasurementMs;

    data.obstacleState = latestObstacleState;
    data.heartbeatAlive = protocol.heartbeatAlive();
    data.motorMoving = robotMoving;

    // Send telemetry to ESP32 over UART.
    // USB Serial remains available for diagnostics.
    telemetry.printJson(esp32Serial, data);
}

// ==================================================
// USB DIAGNOSTIC COMMANDS
// ==================================================

void handleUsbCommand()
{
    if (strcmp(usbCommandBuffer, "LINES") == 0)
    {
        reportLineSensors();
    }
    else if (strcmp(usbCommandBuffer, "DISTANCE") == 0)
    {
        reportObstacleStatus();
    }
    else if (strcmp(usbCommandBuffer, "STOP") == 0)
    {
        stopMotors();
        Serial.println(F("OK:STOP"));
    }
    else if (strcmp(usbCommandBuffer, "STATUS?") == 0)
    {
        Serial.print(F("HEARTBEAT:"));
        Serial.println(
            protocol.heartbeatAlive() ? F("OK") : F("MISSING")
        );

        Serial.print(F("OBSTACLE:"));
        Serial.println(
            obstacleDetector.stateName(latestObstacleState)
        );

        Serial.print(F("DISTANCE_AGE_MS:"));
        Serial.println(millis() - lastDistanceMeasurementMs);

        Serial.print(F("MOTOR_MODE:"));
        Serial.println(
            MOTOR_MOVEMENT_ENABLED
                ? F("SAFETY_GATED")
                : F("DISABLED")
        );

        Serial.print(F("MOVING:"));
        Serial.println(robotMoving ? F("YES") : F("NO"));
    }
    else if (usbCommandBuffer[0] != '\0')
    {
        Serial.println(F("ERROR:UNKNOWN_USB_COMMAND"));
    }
}

void updateUsbCommands()
{
    while (Serial.available() > 0)
    {
        const char incoming =
            static_cast<char>(Serial.read());

        lastUsbCharacterMs = millis();

        if (incoming == '\r')
            continue;

        if (incoming == '\n')
        {
            usbCommandBuffer[usbCommandLength] = '\0';

            handleUsbCommand();

            usbCommandLength = 0;
            usbCommandBuffer[0] = '\0';

            continue;
        }

        if (usbCommandLength < sizeof(usbCommandBuffer) - 1)
        {
            usbCommandBuffer[usbCommandLength++] = incoming;
        }
        else
        {
            usbCommandLength = 0;
            usbCommandBuffer[0] = '\0';

            Serial.println(F("ERROR:USB_COMMAND_TOO_LONG"));
        }
    }

    // Discard incomplete USB commands.
    if (usbCommandLength > 0 &&
        millis() - lastUsbCharacterMs >= USB_COMMAND_TIMEOUT_MS)
    {
        usbCommandLength = 0;
        usbCommandBuffer[0] = '\0';
    }
}

// ==================================================
// AUTONOMOUS LINE FOLLOWER
// ==================================================

void updateLineFollower()
{
    if (!autonomousLineMode)
        return;

    if (!MOTOR_MOVEMENT_ENABLED)
    {
        motors.stop();
        robotMoving = false;
        return;
    }

    const unsigned long now = millis();
    if (now - lastLineControlMs < LINE_CONTROL_INTERVAL_MS)
        return;
    lastLineControlMs = now;

    // The local Uno retains authority over all safety decisions.
    if (!protocol.heartbeatAlive())
    {
        stopMotors();
        return;
    }

    const unsigned long distanceAgeMs = now - lastDistanceMeasurementMs;
    if (latestObstacleState != ObstacleState::CLEAR ||
        distanceAgeMs > 300)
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
        // Ambiguous or lost line: stop instead of guessing a direction.
        motors.stop();
        robotMoving = false;
        return;
    }

    if (robotSafety.permitsMotion(
            latestObstacleState, distanceAgeMs,
            protocol.heartbeatAlive(), leftSpeed, rightSpeed))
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

// ==================================================
// SETUP
// ==================================================

void setup()
{
    Serial.begin(115200);
    esp32Serial.begin(9600);

    motors.begin();
    motors.stop();

    lineSensors.begin();
    ultrasonic.begin();

    protocol.begin();
    protocol.setStopCallback(stopMotors);
    protocol.setDriveCallback(driveMotorsSafely);
    protocol.setModeCallback(setOperatingMode);

    latestDistanceCm = -1.0f;
    latestObstacleState = ObstacleState::INVALID;

    lastDistanceMeasurementMs = 0;
    lastObstacleCheckMs = 0;
    lastSensorReportMs = millis();

    Serial.println(F("Ergeffix Uno initialized."));
    Serial.println(F("ESP32 UART: 9600 baud."));
    Serial.println(F("Telemetry output: ESP32 UART."));
    Serial.println(F("USB diagnostics: 115200 baud."));
    Serial.println(F("Motor control: safety-gated; conservative speed limit."));
    Serial.println(F("Line-follow threshold: 500; dark-is-low: configurable."));
    Serial.println(F("USB commands:"));
    Serial.println(F("  LINES"));
    Serial.println(F("  DISTANCE"));
    Serial.println(F("  STATUS?"));
    Serial.println(F("  STOP"));
}

// ==================================================
// MAIN LOOP
// ==================================================

void loop()
{
    // Handle ESP32 commands, heartbeat and drive timeout.
    protocol.update();

    // Handle USB diagnostics separately.
    updateUsbCommands();

    // Ultrasonic sensing is active only for explicit line/obstacle mode.
    if (autonomousLineMode)
    {
        updateObstacleSensor();
    }

    // Autonomous steering is computed locally on the Uno.
    updateLineFollower();

    // Send JSON telemetry every 500 ms over UART.
    const unsigned long now = millis();

    if (now - lastSensorReportMs >= SENSOR_REPORT_INTERVAL_MS)
    {
        lastSensorReportMs = now;
        reportTelemetry();
    }
}
