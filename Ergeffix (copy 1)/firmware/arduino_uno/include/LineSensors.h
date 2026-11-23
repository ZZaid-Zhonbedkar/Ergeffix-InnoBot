
#pragma once

#include <Arduino.h>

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

private:
    static constexpr uint8_t LEFT_PIN = A0;
    static constexpr uint8_t CENTER_PIN = A1;
    static constexpr uint8_t RIGHT_PIN = A2;
};
