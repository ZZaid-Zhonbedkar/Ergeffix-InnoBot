
#pragma once

#include <Arduino.h>
#include "ObstacleDetector.h"

class RobotSafety
{
public:
    // Returns true only when all required safety conditions pass.
    bool permitsMotion(
        ObstacleState obstacleState,
        unsigned long distanceAgeMs,
        bool heartbeatAlive,
        int leftSpeed,
        int rightSpeed) const;

private:
    // Safety limits. These are initial software settings
    // and must be validated with the real robot.
    static constexpr unsigned long MAX_DISTANCE_AGE_MS = 300;
    static constexpr int MAX_MOTOR_SPEED = 255;
};
