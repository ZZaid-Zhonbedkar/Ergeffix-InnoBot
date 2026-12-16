#pragma once

#include <Arduino.h>
#include "RobotPins.h"

class UltrasonicSensor
{
public:
    void begin();
    float readDistanceCm();

private:
    static constexpr unsigned long ECHO_TIMEOUT_US = 25000;
};
