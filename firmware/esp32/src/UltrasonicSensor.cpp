#include "UltrasonicSensor.h"

void UltrasonicSensor::begin()
{
    pinMode(ULTRASONIC_TRIG_PIN, OUTPUT);
    pinMode(ULTRASONIC_ECHO_PIN, INPUT);
    digitalWrite(ULTRASONIC_TRIG_PIN, LOW);
}

float UltrasonicSensor::readDistanceCm()
{
    digitalWrite(ULTRASONIC_TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(ULTRASONIC_TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(ULTRASONIC_TRIG_PIN, LOW);

    const unsigned long duration = pulseIn(
        ULTRASONIC_ECHO_PIN,
        HIGH,
        ECHO_TIMEOUT_US
    );

    if (duration == 0)
        return -1.0f;

    const float distanceCm = duration / 58.0f;
    if (distanceCm < 2.0f || distanceCm > 400.0f)
        return -1.0f;

    return distanceCm;
}
