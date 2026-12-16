#include "RobotSafety.h"

bool RobotSafety::permitsMotion(
    ObstacleState obstacleState,
    unsigned long distanceAgeMs,
    bool controllerAlive,
    int leftSpeed,
    int rightSpeed) const
{
    if (leftSpeed == 0 && rightSpeed == 0)
        return true;

    if (leftSpeed < -MAX_MOTOR_SPEED || leftSpeed > MAX_MOTOR_SPEED ||
        rightSpeed < -MAX_MOTOR_SPEED || rightSpeed > MAX_MOTOR_SPEED)
        return false;

    if (!controllerAlive)
        return false;

    if (distanceAgeMs > MAX_DISTANCE_AGE_MS)
        return false;

    return obstacleState == ObstacleState::CLEAR;
}

bool RobotSafety::permitsManualMotion(
    bool controllerAlive,
    int leftSpeed,
    int rightSpeed) const
{
    if (leftSpeed == 0 && rightSpeed == 0)
        return true;

    if (leftSpeed < -MAX_MOTOR_SPEED || leftSpeed > MAX_MOTOR_SPEED ||
        rightSpeed < -MAX_MOTOR_SPEED || rightSpeed > MAX_MOTOR_SPEED)
        return false;

    return controllerAlive;
}
