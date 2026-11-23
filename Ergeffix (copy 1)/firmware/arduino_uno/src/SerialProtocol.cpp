
#include "SerialProtocol.h"
#include <string.h>
#include <stdlib.h>
#include <stdio.h>

SerialProtocol::SerialProtocol(Stream& port)
    : _port(port)
{
}

void SerialProtocol::begin()
{
    messageLength = 0;
    messageBuffer[0] = '\0';

    lastHeartbeatMs = 0;
    lastDriveCommandMs = 0;

    heartbeatReceived = false;
    timeoutStopSent = false;
    driveCommandActive = false;
}

void SerialProtocol::update()
{
    while (_port.available() > 0)
    {
        const char incoming = static_cast<char>(_port.read());

        if (incoming == '\r')
            continue;

        if (incoming == '\n')
        {
            messageBuffer[messageLength] = '\0';
            processMessage();

            messageLength = 0;
            messageBuffer[0] = '\0';
            continue;
        }

        if (messageLength < MAX_MESSAGE_LENGTH - 1)
        {
            messageBuffer[messageLength++] = incoming;
        }
        else
        {
            // Discard the oversized message.
            messageLength = 0;
            messageBuffer[0] = '\0';

            while (_port.available() > 0)
            {
                if (_port.read() == '\n')
                    break;
            }

            sendStatus("ERROR:MESSAGE_TOO_LONG");
        }
    }

    const unsigned long now = millis();

    if (heartbeatReceived &&
        now - lastHeartbeatMs >= HEARTBEAT_TIMEOUT_MS)
    {
        stopForSafety("ERROR:HEARTBEAT_TIMEOUT");
        heartbeatReceived = false;
    }

    if (driveCommandActive &&
        now - lastDriveCommandMs >= DRIVE_TIMEOUT_MS)
    {
        stopForSafety("ERROR:DRIVE_TIMEOUT");
    }
}

void SerialProtocol::processMessage()
{
    if (strcmp(messageBuffer, "PING") == 0)
    {
        lastHeartbeatMs = millis();
        heartbeatReceived = true;
        timeoutStopSent = false;

        sendStatus("PONG");
        return;
    }

    if (strcmp(messageBuffer, "STOP") == 0)
    {
        stopForSafety("ACK:STOP");
        return;
    }

    if (strcmp(messageBuffer, "MODE:MANUAL") == 0 ||
        strcmp(messageBuffer, "MODE:LINE") == 0)
    {
        if (!heartbeatAlive())
        {
            stopForSafety("ERROR:NO_HEARTBEAT");
            return;
        }

        if (_modeCallback == nullptr ||
            !_modeCallback(strcmp(messageBuffer, "MODE:LINE") == 0))
        {
            stopForSafety("ERROR:MODE_REJECTED");
            return;
        }

        driveCommandActive = false;
        sendStatus(strcmp(messageBuffer, "MODE:LINE") == 0
            ? "ACK:MODE_LINE" : "ACK:MODE_MANUAL");
        return;
    }

    if (strcmp(messageBuffer, "STATUS?") == 0)
    {
        sendStatus(
            heartbeatAlive()
                ? "STATUS:READY"
                : "STATUS:NO_HEARTBEAT"
        );
        return;
    }

    if (strncmp(messageBuffer, "DRIVE:", 6) == 0)
    {
        if (!heartbeatAlive())
        {
            stopForSafety("ERROR:NO_HEARTBEAT");
            return;
        }

        int leftSpeed = 0;
        int rightSpeed = 0;
        char trailing = '\0';

        const int parsed = sscanf(
            messageBuffer + 6,
            "%d,%d%c",
            &leftSpeed,
            &rightSpeed,
            &trailing
        );

        if (parsed != 2 ||
            leftSpeed < -255 || leftSpeed > 255 ||
            rightSpeed < -255 || rightSpeed > 255)
        {
            sendStatus("ERROR:INVALID_DRIVE");
            return;
        }

        if (_driveCallback == nullptr)
        {
            stopForSafety("ERROR:DRIVE_UNAVAILABLE");
            return;
        }

        // The callback performs the final safety decision.
        const bool accepted =
            _driveCallback(leftSpeed, rightSpeed);

        if (!accepted)
        {
            driveCommandActive = false;

            if (_stopCallback != nullptr)
                _stopCallback();

            sendStatus("ERROR:DRIVE_BLOCKED");
            return;
        }

        lastDriveCommandMs = millis();
        driveCommandActive =
            (leftSpeed != 0 || rightSpeed != 0);

        sendStatus(
            driveCommandActive
                ? "ACK:DRIVE"
                : "ACK:DRIVE_STOPPED"
        );

        return;
    }

    sendStatus("ERROR:UNKNOWN_COMMAND");
}

void SerialProtocol::stopForSafety(const char* reason)
{
    driveCommandActive = false;

    if (_stopCallback != nullptr)
        _stopCallback();

    sendStatus(reason);
}

void SerialProtocol::sendStatus(const char* status)
{
    _port.println(status);
}

bool SerialProtocol::heartbeatAlive() const
{
    if (!heartbeatReceived)
        return false;

    return millis() - lastHeartbeatMs < HEARTBEAT_TIMEOUT_MS;
}

void SerialProtocol::setStopCallback(StopCallback callback)
{
    _stopCallback = callback;
}

void SerialProtocol::setDriveCallback(DriveCallback callback)
{
    _driveCallback = callback;
}

void SerialProtocol::setModeCallback(ModeCallback callback)
{
    _modeCallback = callback;
}
