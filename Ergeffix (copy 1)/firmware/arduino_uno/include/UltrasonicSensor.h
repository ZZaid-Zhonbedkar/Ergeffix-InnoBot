
#pragma once

#include <Arduino.h>

class UltrasonicSensor
{
public:
    void begin();

    // Returns distance in centimetres.
    // Returns -1.0f if no valid echo is received.
    float readDistanceCm();

private:
    static constexpr uint8_t TRIG_PIN = 11;
    static constexpr uint8_t ECHO_PIN = 12;

    // Maximum wait for the echo pulse: 25 ms.
    static constexpr unsigned long ECHO_TIMEOUT_US = 25000;
};
