#include "RobotSafety.h"

bool RobotSafety::permitsMotion(
    ObstacleState obstacleState,
    unsigned long distanceAgeMs,
    bool heartbeatAlive,
    int leftSpeed,
    int rightSpeed) const
{
    // Stopping must always be allowed, even if sensor data is invalid.
    if (leftSpeed == 0 && rightSpeed == 0)
    {
        return true;
    }

    // Reject speeds outside the supported motor range.
    if (leftSpeed < -MAX_MOTOR_SPEED ||
        leftSpeed > MAX_MOTOR_SPEED ||
        rightSpeed < -MAX_MOTOR_SPEED ||
        rightSpeed > MAX_MOTOR_SPEED)
    {
        return false;
    }

    // Require a live ESP32 heartbeat.
    if (!heartbeatAlive)
    {
        return false;
    }

    // Reject missing or outdated distance measurements.
    if (distanceAgeMs > MAX_DISTANCE_AGE_MS)
    {
        return false;
    }

    // Movement is allowed only when the path is confirmed clear.
    if (obstacleState != ObstacleState::CLEAR)
    {
        return false;
    }

    return true;
}

bool RobotSafety::permitsManualMotion(
    bool heartbeatAlive,
    int leftSpeed,
    int rightSpeed) const
{
    if (leftSpeed == 0 && rightSpeed == 0)
    {
        return true;
    }

    if (leftSpeed < -MAX_MOTOR_SPEED ||
        leftSpeed > MAX_MOTOR_SPEED ||
        rightSpeed < -MAX_MOTOR_SPEED ||
        rightSpeed > MAX_MOTOR_SPEED)
    {
        return false;
    }

    return heartbeatAlive;
}
