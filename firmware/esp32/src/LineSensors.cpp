#include "LineSensors.h"

void LineSensors::begin()
{
    pinMode(LINE_LEFT_PIN, INPUT);
    pinMode(LINE_CENTER_PIN, INPUT);
    pinMode(LINE_RIGHT_PIN, INPUT);
    analogReadResolution(12);
}

LineSensorReading LineSensors::read() const
{
    LineSensorReading reading;
    reading.left = analogRead(LINE_LEFT_PIN);
    reading.center = analogRead(LINE_CENTER_PIN);
    reading.right = analogRead(LINE_RIGHT_PIN);
    return reading;
}
