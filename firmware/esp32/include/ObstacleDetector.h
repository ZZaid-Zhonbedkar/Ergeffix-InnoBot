#pragma once

#include <Arduino.h>

enum class ObstacleState
{
    CLEAR,
    CAUTION,
    TOO_CLOSE,
    INVALID
};

class ObstacleDetector
{
public:
    ObstacleState evaluate(float distanceCm) const;
    const char* stateName(ObstacleState state) const;
};
