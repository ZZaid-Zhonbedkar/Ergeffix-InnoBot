
#pragma once

#include <Arduino.h>

struct TelemetrySnapshot
{
    bool available = false;

    unsigned long uptimeMs = 0;

    int lineLeft = 0;
    int lineCenter = 0;
    int lineRight = 0;

    float distanceCm = -1.0f;
    unsigned long distanceAgeMs = 0;

    String obstacleState = "UNKNOWN";
    bool heartbeatAlive = false;
    bool motorMoving = false;

    unsigned long receivedAtMs = 0;
};

class TelemetryStore
{
public:
    // Parse a JSON telemetry line received from the Uno.
    bool updateFromJson(const String& jsonLine);

    // Return the latest stored snapshot.
    const TelemetrySnapshot& snapshot() const;

    // Convert the latest snapshot to JSON for the HTTP API.
    String toJson() const;

private:
    TelemetrySnapshot latest;

    bool readNumber(
        const String& json,
        const char* key,
        long& result
    ) const;

    bool readBoolean(
        const String& json,
        const char* key,
        bool& result
    ) const;

    bool readString(
        const String& json,
        const char* key,
        String& result
    ) const;
};
