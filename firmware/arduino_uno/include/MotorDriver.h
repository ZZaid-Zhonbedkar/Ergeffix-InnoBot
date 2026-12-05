#pragma once

#include <Arduino.h>

class MotorDriver
{
public:
    void begin();

    void setLeftMotor(int speed);
    void setRightMotor(int speed);

    void stop();
};