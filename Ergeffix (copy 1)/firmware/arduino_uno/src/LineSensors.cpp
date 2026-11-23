
#include "LineSensors.h"

void LineSensors::begin()
{
    pinMode(LEFT_PIN, INPUT);
    pinMode(CENTER_PIN, INPUT);
    pinMode(RIGHT_PIN, INPUT);
}

LineSensorReading LineSensors::read() const
{
    LineSensorReading reading;

    reading.left = analogRead(LEFT_PIN);
    reading.center = analogRead(CENTER_PIN);
    reading.right = analogRead(RIGHT_PIN);

    return reading;
}
