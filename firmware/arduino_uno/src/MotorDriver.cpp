#include "MotorDriver.h"
#include "RobotPins.h"

static void driveMotor(
    uint8_t pwmPin,
    uint8_t in1,
    uint8_t in2,
    int speed)
{
    speed = constrain(speed, -255, 255);

    if (speed > 0)
    {
        digitalWrite(in1, HIGH);
        digitalWrite(in2, LOW);
    }
    else if (speed < 0)
    {
        digitalWrite(in1, LOW);
        digitalWrite(in2, HIGH);
    }
    else
    {
        digitalWrite(in1, LOW);
        digitalWrite(in2, LOW);
    }

    analogWrite(pwmPin, abs(speed));
}

void MotorDriver::begin()
{
    pinMode(MOTOR_LEFT_PWM, OUTPUT);
    pinMode(MOTOR_LEFT_IN1, OUTPUT);
    pinMode(MOTOR_LEFT_IN2, OUTPUT);

    pinMode(MOTOR_RIGHT_PWM, OUTPUT);
    pinMode(MOTOR_RIGHT_IN1, OUTPUT);
    pinMode(MOTOR_RIGHT_IN2, OUTPUT);

    stop();
}

void MotorDriver::setLeftMotor(int speed)
{
    driveMotor(
        MOTOR_LEFT_PWM,
        MOTOR_LEFT_IN1,
        MOTOR_LEFT_IN2,
        speed);
}

void MotorDriver::setRightMotor(int speed)
{
    driveMotor(
        MOTOR_RIGHT_PWM,
        MOTOR_RIGHT_IN1,
        MOTOR_RIGHT_IN2,
        speed);
}

void MotorDriver::stop()
{
    setLeftMotor(0);
    setRightMotor(0);
}