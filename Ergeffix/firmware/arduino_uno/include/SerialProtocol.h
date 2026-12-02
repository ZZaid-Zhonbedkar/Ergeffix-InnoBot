
#pragma once

#include <Arduino.h>

class SerialProtocol
{
public:
    using StopCallback = void (*)();
    using DriveCallback = bool (*)(int leftSpeed, int rightSpeed);
    using ModeCallback = bool (*)(bool autonomous);

    explicit SerialProtocol(Stream& port);

    void begin();
    void update();

    void sendStatus(const char* status);
    bool heartbeatAlive() const;

    void setStopCallback(StopCallback callback);
    void setDriveCallback(DriveCallback callback);
    void setModeCallback(ModeCallback callback);

private:
    static constexpr unsigned long HEARTBEAT_TIMEOUT_MS = 3000;
    static constexpr unsigned long DRIVE_TIMEOUT_MS = 300;
    static constexpr size_t MAX_MESSAGE_LENGTH = 48;

    Stream& _port;

    StopCallback _stopCallback = nullptr;
    DriveCallback _driveCallback = nullptr;
    ModeCallback _modeCallback = nullptr;

    char messageBuffer[MAX_MESSAGE_LENGTH];
    size_t messageLength = 0;

    unsigned long lastHeartbeatMs = 0;
    unsigned long lastDriveCommandMs = 0;

    bool heartbeatReceived = false;
    bool timeoutStopSent = false;
    bool driveCommandActive = false;

    void processMessage();
    void stopForSafety(const char* reason);
};
