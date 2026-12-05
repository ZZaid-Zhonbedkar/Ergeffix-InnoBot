
#include "UltrasonicSensor.h"

void UltrasonicSensor::begin()
{
    pinMode(TRIG_PIN, OUTPUT);
    pinMode(ECHO_PIN, INPUT);

    digitalWrite(TRIG_PIN, LOW);
}

float UltrasonicSensor::readDistanceCm()
{
    // Ensure a clean trigger pulse.
    digitalWrite(TRIG_PIN, LOW);
    delayMicroseconds(2);

    // HC-SR04 requires a trigger pulse of at least 10 us.
    digitalWrite(TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);

    // Measure the echo pulse, with a finite timeout.
    const unsigned long duration =
        pulseIn(ECHO_PIN, HIGH, ECHO_TIMEOUT_US);

    // A zero duration means no echo arrived before timeout.
    if (duration == 0)
    {
        return -1.0f;
    }

    // Sound travels to the object and back.
    // Approximate conversion: duration / 58 = centimetres.
    const float distanceCm = duration / 58.0f;

    // HC-SR04's commonly specified range is about 2–400 cm.
    if (distanceCm < 2.0f || distanceCm > 400.0f)
    {
        return -1.0f;
    }

    return distanceCm;
}
