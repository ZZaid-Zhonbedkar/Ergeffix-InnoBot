#pragma once

#include <Arduino.h>
#include "ObstacleDetector.h"

class RobotSafety
{
public:
    bool permitsMotion(ObstacleState obstacleState,
                       unsigned long distanceAgeMs,
                       bool controllerAlive,
                       int leftSpeed,
                       int rightSpeed) const;

    bool permitsManualMotion(bool controllerAlive,
                             int leftSpeed,
                             int rightSpeed) const;

private:
    static constexpr unsigned long MAX_DISTANCE_AGE_MS = 300;
    static constexpr int MAX_MOTOR_SPEED = 255;
};
