#include "TelemetryStore.h"

#include <stdlib.h>

bool TelemetryStore::readNumber(
    const String& json,
    const char* key,
    long& result
) const
{
    const String searchKey = String("\"") + key + "\":";
    int position = json.indexOf(searchKey);

    if (position < 0)
        return false;

    position += searchKey.length();

    while (position < static_cast<int>(json.length()) &&
           json[position] == ' ')
    {
        ++position;
    }

    if (position >= static_cast<int>(json.length()) ||
        json[position] == 'n')
    {
        return false;
    }

    const char* start = json.c_str() + position;
    char* end = nullptr;

    const long value = strtol(start, &end, 10);

    if (end == start)
        return false;

    result = value;
    return true;
}

bool TelemetryStore::readBoolean(
    const String& json,
    const char* key,
    bool& result
) const
{
    const String searchKey = String("\"") + key + "\":";
    int position = json.indexOf(searchKey);

    if (position < 0)
        return false;

    position += searchKey.length();

    while (position < static_cast<int>(json.length()) &&
           json[position] == ' ')
    {
        ++position;
    }

    if (json.startsWith("true", position))
    {
        result = true;
        return true;
    }

    if (json.startsWith("false", position))
    {
        result = false;
        return true;
    }

    return false;
}

bool TelemetryStore::readString(
    const String& json,
    const char* key,
    String& result
) const
{
    const String searchKey = String("\"") + key + "\":\"";
    int position = json.indexOf(searchKey);

    if (position < 0)
        return false;

    position += searchKey.length();

    const int end = json.indexOf('"', position);

    if (end < 0)
        return false;

    result = json.substring(position, end);
    return true;
}

bool TelemetryStore::updateFromJson(const String& jsonLine)
{
    // Reject unrelated JSON messages.
    if (jsonLine.indexOf("\"type\":\"telemetry\"") < 0)
        return false;

    TelemetrySnapshot next = latest;
    long number = 0;

    if (!readNumber(jsonLine, "uptime_ms", number))
        return false;
    next.uptimeMs = static_cast<unsigned long>(number);

    if (!readNumber(jsonLine, "line_left", number))
        return false;
    next.lineLeft = static_cast<int>(number);

    if (!readNumber(jsonLine, "line_center", number))
        return false;
    next.lineCenter = static_cast<int>(number);

    if (!readNumber(jsonLine, "line_right", number))
        return false;
    next.lineRight = static_cast<int>(number);

    if (!readNumber(jsonLine, "distance_age_ms", number))
        return false;
    next.distanceAgeMs = static_cast<unsigned long>(number);

    // A JSON null distance means that the sensor reading is invalid.
    const String distanceKey = "\"distance_cm\":";
    const int distancePosition = jsonLine.indexOf(distanceKey);

    if (distancePosition < 0)
        return false;

    const int valuePosition =
        distancePosition + distanceKey.length();

    if (jsonLine.startsWith("null", valuePosition))
    {
        next.distanceCm = -1.0f;
    }
    else
    {
        const char* start = jsonLine.c_str() + valuePosition;
        char* end = nullptr;
        const float distance = strtof(start, &end);

        if (end == start)
            return false;

        next.distanceCm = distance;
    }

    if (!readString(jsonLine, "obstacle_state", next.obstacleState))
        return false;

    if (!readBoolean(jsonLine, "heartbeat_alive", next.heartbeatAlive))
        return false;

    if (!readBoolean(jsonLine, "motor_moving", next.motorMoving))
        return false;

    next.available = true;
    next.receivedAtMs = millis();

    latest = next;
    return true;
}

const TelemetrySnapshot& TelemetryStore::snapshot() const
{
    return latest;
}

String TelemetryStore::toJson() const
{
    if (!latest.available)
    {
        return "{\"available\":false,"
               "\"message\":\"Waiting for ESP32 robot telemetry\"}";
    }

    String json = "{\"available\":true";

    json += ",\"uptime_ms\":";
    json += String(latest.uptimeMs);

    json += ",\"line_left\":";
    json += String(latest.lineLeft);

    json += ",\"line_center\":";
    json += String(latest.lineCenter);

    json += ",\"line_right\":";
    json += String(latest.lineRight);

    json += ",\"distance_cm\":";
    if (latest.distanceCm < 0.0f)
        json += "null";
    else
        json += String(latest.distanceCm, 1);

    json += ",\"distance_age_ms\":";
    json += String(latest.distanceAgeMs);

    json += ",\"obstacle_state\":\"";
    json += latest.obstacleState;
    json += "\"";

    json += ",\"heartbeat_alive\":";
    json += latest.heartbeatAlive ? "true" : "false";

    json += ",\"motor_moving\":";
    json += latest.motorMoving ? "true" : "false";

    json += ",\"telemetry_age_ms\":";
    json += String(millis() - latest.receivedAtMs);

    json += "}";

    return json;
}

void TelemetryStore::updateLocal(
    unsigned long uptimeMs,
    int lineLeft,
    int lineCenter,
    int lineRight,
    float distanceCm,
    unsigned long distanceAgeMs,
    const String& obstacleState,
    bool controllerAlive,
    bool motorMoving
)
{
    latest.available = true;
    latest.uptimeMs = uptimeMs;
    latest.lineLeft = lineLeft;
    latest.lineCenter = lineCenter;
    latest.lineRight = lineRight;
    latest.distanceCm = distanceCm;
    latest.distanceAgeMs = distanceAgeMs;
    latest.obstacleState = obstacleState;
    latest.heartbeatAlive = controllerAlive;
    latest.motorMoving = motorMoving;
    latest.receivedAtMs = millis();
}
