
#include "Esp32SerialLink.h"

#include <stdlib.h>

// UART2 wiring:
// ESP32 GPIO16 (RX) <- Arduino Uno D3 (TX) through a
// suitable 5V-to-3.3V level shifter.
// ESP32 GPIO17 (TX) -> Arduino Uno D2 (RX).
static constexpr int ESP32_UART_RX_PIN = 16;
static constexpr int ESP32_UART_TX_PIN = 17;

static constexpr unsigned long UART_BAUD_RATE = 9600;

void Esp32SerialLink::begin()
{
    Serial2.begin(
        UART_BAUD_RATE,
        SERIAL_8N1,
        ESP32_UART_RX_PIN,
        ESP32_UART_TX_PIN
    );

    incomingLine = "";
    incomingLine.reserve(MAX_INCOMING_LINE_LENGTH);

    statusLine = "UART:STARTING";

    lastHeartbeatSentMs = millis();
    lastPongMs = 0;

    receivedPong = false;
}

void Esp32SerialLink::update()
{
    while (Serial2.available() > 0)
    {
        const char incoming =
            static_cast<char>(Serial2.read());

        if (incoming == '\r')
        {
            continue;
        }

        if (incoming == '\n')
        {
            if (incomingLine.length() > 0)
            {
                processLine(incomingLine);
            }

            incomingLine = "";
            continue;
        }

        if (incomingLine.length() < MAX_INCOMING_LINE_LENGTH)
        {
            incomingLine += incoming;
        }
        else
        {
            // Reject an oversized line rather than parsing
            // a potentially truncated command or JSON record.
            incomingLine = "";
            statusLine = "ERROR:UART_LINE_TOO_LONG";
        }
    }

    const unsigned long now = millis();

    if (now - lastHeartbeatSentMs >= HEARTBEAT_INTERVAL_MS)
    {
        sendHeartbeat();
    }
}

void Esp32SerialLink::sendHeartbeat()
{
    sendLine("PING");
    lastHeartbeatSentMs = millis();
}

bool Esp32SerialLink::sendDrive(
    int leftSpeed,
    int rightSpeed
)
{
    // A zero-speed command always requests a stop.
    if (leftSpeed == 0 && rightSpeed == 0)
    {
        sendStop();
        return true;
    }

    // Never request movement if the Uno heartbeat is missing.
    if (!heartbeatAlive())
    {
        statusLine = "ERROR:NO_UNO_HEARTBEAT";
        sendStop();
        return false;
    }

    // Validate both motor speeds before constructing a command.
    if (leftSpeed < -MAX_MOTOR_SPEED ||
        leftSpeed > MAX_MOTOR_SPEED ||
        rightSpeed < -MAX_MOTOR_SPEED ||
        rightSpeed > MAX_MOTOR_SPEED)
    {
        statusLine = "ERROR:INVALID_DRIVE_SPEED";
        sendStop();
        return false;
    }

    String command = "DRIVE:";
    command += String(leftSpeed);
    command += ",";
    command += String(rightSpeed);

    sendLine(command);

    // This confirms transmission only, not motor movement.
    // The Uno must independently validate every command.
    return true;
}

bool Esp32SerialLink::sendMode(bool autonomous)
{
    if (!heartbeatAlive())
    {
        statusLine = "ERROR:NO_UNO_HEARTBEAT";
        sendStop();
        return false;
    }

    sendLine(autonomous ? "MODE:LINE" : "MODE:MANUAL");
    return true;
}

void Esp32SerialLink::sendStop()
{
    sendLine("STOP");
}

bool Esp32SerialLink::heartbeatAlive() const
{
    return receivedPong &&
           (millis() - lastPongMs < HEARTBEAT_TIMEOUT_MS);
}

const String& Esp32SerialLink::lastStatus() const
{
    return statusLine;
}

void Esp32SerialLink::setTelemetryCallback(
    TelemetryCallback callback
)
{
    telemetryCallback = callback;
}

void Esp32SerialLink::processLine(const String& line)
{
    if (line == "PONG")
    {
        receivedPong = true;
        lastPongMs = millis();
        statusLine = "PONG";
        return;
    }

    // Forward complete telemetry records to TelemetryStore.
    if (line.startsWith("{") &&
        line.indexOf("\"type\":\"telemetry\"") >= 0)
    {
        if (telemetryCallback != nullptr &&
            telemetryCallback(line))
        {
            statusLine = "TELEMETRY:OK";
        }
        else
        {
            statusLine = "ERROR:TELEMETRY_PARSE";
        }

        return;
    }

    // Preserve other Uno replies, such as ACK and ERROR messages.
    statusLine = line;
}

void Esp32SerialLink::sendLine(const String& line)
{
    Serial2.print(line);
    Serial2.write('\n');
}
