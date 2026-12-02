
#include "RobotTelemetry.h"

void RobotTelemetry::printJson(
    Stream& output,
    const RobotTelemetryData& data
) const
{
    output.print("{\"type\":\"telemetry\"");

    output.print(",\"uptime_ms\":");
    output.print(data.uptimeMs);

    output.print(",\"line_left\":");
    output.print(data.lineLeft);

    output.print(",\"line_center\":");
    output.print(data.lineCenter);

    output.print(",\"line_right\":");
    output.print(data.lineRight);

    output.print(",\"distance_cm\":");
    if (data.distanceCm < 0.0f)
    {
        output.print("null");
    }
    else
    {
        output.print(data.distanceCm, 1);
    }

    output.print(",\"distance_age_ms\":");
    output.print(data.distanceAgeMs);

    output.print(",\"obstacle_state\":\"");
    output.print(
        data.obstacleState == ObstacleState::CLEAR ? "CLEAR" :
        data.obstacleState == ObstacleState::CAUTION ? "CAUTION" :
        data.obstacleState == ObstacleState::TOO_CLOSE ? "TOO_CLOSE" :
        "INVALID"
    );
    output.print("\"");

    output.print(",\"heartbeat_alive\":");
    output.print(data.heartbeatAlive ? "true" : "false");

    output.print(",\"motor_moving\":");
    output.print(data.motorMoving ? "true" : "false");

    output.println("}");
}
