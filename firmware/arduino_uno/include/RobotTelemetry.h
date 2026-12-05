
#pragma once

#include <Arduino.h>
#include "LineSensors.h"
#include "ObstacleDetector.h"

struct RobotTelemetryData
{
    unsigned long uptimeMs;

    int lineLeft;
    int lineCenter;
    int lineRight;

    float distanceCm;
    unsigned long distanceAgeMs;

    ObstacleState obstacleState;
    bool heartbeatAlive;
    bool motorMoving;
};

class RobotTelemetry
{
public:
    // Print one telemetry record as a JSON line over USB serial.
    void printJson(
        Stream& output,
        const RobotTelemetryData& data
    ) const;
};
