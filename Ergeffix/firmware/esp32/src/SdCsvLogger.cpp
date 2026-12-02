
#include "SdCsvLogger.h"

#include <SPI.h>
#include <SD.h>

bool SdCsvLogger::begin()
{
    ready = false;
    errorMessage = "SD_INITIALIZATION_FAILED";

    SPI.begin(
        SD_SCK_PIN,
        SD_MISO_PIN,
        SD_MOSI_PIN,
        SD_CS_PIN
    );

    if (!SD.begin(SD_CS_PIN, SPI))
    {
        errorMessage = "SD_CARD_NOT_FOUND_OR_MOUNT_FAILED";
        return false;
    }

    if (SD.cardType() == CARD_NONE)
    {
        errorMessage = "NO_SD_CARD";
        return false;
    }

    if (!ensureHeader(
            ENVIRONMENT_FILE,
            "timestamp_ms,temperature_valid,temperature_c,"
            "humidity_valid,humidity_percent,ldr_raw,ldr_adc_percent"))
    {
        errorMessage = "ENVIRONMENT_CSV_INITIALIZATION_FAILED";
        return false;
    }

    if (!ensureHeader(
            ROBOT_FILE,
            "timestamp_ms,uptime_ms,line_left,line_center,line_right,"
            "distance_cm,distance_age_ms,obstacle_state,"
            "heartbeat_alive,motor_moving,telemetry_age_ms"))
    {
        errorMessage = "ROBOT_CSV_INITIALIZATION_FAILED";
        return false;
    }

    ready = true;
    errorMessage = "";

    lastRobotLogMs = millis();
    lastEnvironmentSampleMs = 0;
    hasLoggedEnvironment = false;

    return true;
}

bool SdCsvLogger::ensureHeader(
    const char* path,
    const char* header
)
{
    if (SD.exists(path))
    {
        File existing = SD.open(path, FILE_READ);
        if (!existing)
            return false;

        const bool hasContent = existing.size() > 0;
        existing.close();

        if (hasContent)
            return true;
    }

    File file = SD.open(path, FILE_WRITE);
    if (!file)
        return false;

    file.println(header);
    file.flush();

    const bool success = file.getWriteError() == 0;
    file.close();

    return success;
}

void SdCsvLogger::update(
    const EnvironmentalReading& environment,
    const TelemetrySnapshot& robot
)
{
    if (!ready)
        return;

    // Log each new DHT/LDR sample once.
    if (environment.sampledAtMs != 0 &&
        (!hasLoggedEnvironment ||
         environment.sampledAtMs != lastEnvironmentSampleMs))
    {
        if (appendEnvironment(environment))
        {
            lastEnvironmentSampleMs = environment.sampledAtMs;
            hasLoggedEnvironment = true;
        }
        else
        {
            errorMessage = "ENVIRONMENT_CSV_WRITE_FAILED";
        }
    }

    // Robot telemetry is logged at most once per second.
    const unsigned long now = millis();

    if (robot.available &&
        now - lastRobotLogMs >= ROBOT_LOG_INTERVAL_MS)
    {
        lastRobotLogMs = now;

        if (!appendRobot(robot))
            errorMessage = "ROBOT_CSV_WRITE_FAILED";
    }
}

bool SdCsvLogger::appendEnvironment(
    const EnvironmentalReading& reading
)
{
    File file = SD.open(ENVIRONMENT_FILE, FILE_APPEND);
    if (!file)
        return false;

    file.print(reading.sampledAtMs);
    file.print(',');

    file.print(reading.temperatureValid ? 1 : 0);
    file.print(',');

    if (reading.temperatureValid)
        file.print(reading.temperatureC, 2);
    file.print(',');

    file.print(reading.humidityValid ? 1 : 0);
    file.print(',');

    if (reading.humidityValid)
        file.print(reading.humidityPercent, 2);
    file.print(',');

    file.print(reading.ldrRaw);
    file.print(',');

    file.println(reading.ldrAdcPercent, 2);

    file.flush();
    const bool success = file.getWriteError() == 0;
    file.close();

    return success;
}

bool SdCsvLogger::appendRobot(
    const TelemetrySnapshot& reading
)
{
    File file = SD.open(ROBOT_FILE, FILE_APPEND);
    if (!file)
        return false;

    file.print(reading.receivedAtMs);
    file.print(',');

    file.print(reading.uptimeMs);
    file.print(',');

    file.print(reading.lineLeft);
    file.print(',');

    file.print(reading.lineCenter);
    file.print(',');

    file.print(reading.lineRight);
    file.print(',');

    if (reading.distanceCm >= 0.0f)
        file.print(reading.distanceCm, 1);
    file.print(',');

    file.print(reading.distanceAgeMs);
    file.print(',');

    file.print(reading.obstacleState);
    file.print(',');

    file.print(reading.heartbeatAlive ? 1 : 0);
    file.print(',');

    file.print(reading.motorMoving ? 1 : 0);
    file.print(',');

    file.println(millis() - reading.receivedAtMs);

    file.flush();
    const bool success = file.getWriteError() == 0;
    file.close();

    return success;
}

bool SdCsvLogger::isReady() const
{
    return ready;
}

const String& SdCsvLogger::lastError() const
{
    return errorMessage;
}
