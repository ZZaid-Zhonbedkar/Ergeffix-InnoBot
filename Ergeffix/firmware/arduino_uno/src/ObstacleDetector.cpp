
#include "ObstacleDetector.h"

ObstacleState ObstacleDetector::evaluate(float distanceCm) const
{
    // Reject zero, negative, NaN, and out-of-range readings.
    if (!(distanceCm > 0.0f) || distanceCm > 400.0f)
    {
        return ObstacleState::INVALID;
    }

    if (distanceCm <= 15.0f)
    {
        return ObstacleState::TOO_CLOSE;
    }

    if (distanceCm <= 30.0f)
    {
        return ObstacleState::CAUTION;
    }

    return ObstacleState::CLEAR;
}

const char* ObstacleDetector::stateName(ObstacleState state) const
{
    switch (state)
    {
        case ObstacleState::CLEAR:
            return "CLEAR";

        case ObstacleState::CAUTION:
            return "CAUTION";

        case ObstacleState::TOO_CLOSE:
            return "TOO_CLOSE";

        case ObstacleState::INVALID:
            return "INVALID";

        default:
            return "UNKNOWN";
    }
}
