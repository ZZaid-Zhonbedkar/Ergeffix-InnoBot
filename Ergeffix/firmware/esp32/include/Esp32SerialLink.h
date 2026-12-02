
#pragma once

#include <Arduino.h>
#include "Esp32SerialLink.h"
#include "TelemetryStore.h"

class Esp32SerialLink
{
public:
    using TelemetryCallback = bool (*)(const String& jsonLine);

    void begin();
    void update();

    void sendHeartbeat();
    bool sendDrive(int leftSpeed, int rightSpeed);
    bool sendMode(bool autonomous);
    void sendStop();

    bool heartbeatAlive() const;
    const String& lastStatus() const;

    void setTelemetryCallback(TelemetryCallback callback);

private:
    static constexpr unsigned long HEARTBEAT_INTERVAL_MS = 1000;
    static constexpr unsigned long HEARTBEAT_TIMEOUT_MS = 3000;
    static constexpr int MAX_MOTOR_SPEED = 255;
    static constexpr size_t MAX_INCOMING_LINE_LENGTH = 512;

    unsigned long lastHeartbeatSentMs = 0;
    unsigned long lastPongMs = 0;

    bool receivedPong = false;

    String incomingLine;
    String statusLine;

    TelemetryCallback telemetryCallback = nullptr;

    void processLine(const String& line);
    void sendLine(const String& line);
};
