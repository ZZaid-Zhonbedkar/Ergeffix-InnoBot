#pragma once

#include <Arduino.h>
#include "RobotPins.h"

struct LineSensorReading
{
    int left;
    int center;
    int right;
};

class LineSensors
{
public:
    void begin();
    LineSensorReading read() const;
};
