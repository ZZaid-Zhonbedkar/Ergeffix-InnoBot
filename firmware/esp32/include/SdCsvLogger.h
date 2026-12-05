
#pragma once

#include <Arduino.h>
#include "Esp32Sensors.h"
#include "TelemetryStore.h"

class SdCsvLogger
{
public:
    bool begin();
    void update(
        const EnvironmentalReading& environment,
        const TelemetrySnapshot& robot
    );

    bool isReady() const;
    const String& lastError() const;

    static constexpr const char* ENVIRONMENT_FILE =
        "/environment.csv";

    static constexpr const char* ROBOT_FILE =
        "/robot.csv";

private:
    static constexpr uint8_t SD_CS_PIN = 5;
    static constexpr uint8_t SD_SCK_PIN = 18;
    static constexpr uint8_t SD_MISO_PIN = 19;
    static constexpr uint8_t SD_MOSI_PIN = 23;

    static constexpr unsigned long ROBOT_LOG_INTERVAL_MS = 1000;

    bool ready = false;
    String errorMessage = "NOT_INITIALIZED";

    unsigned long lastRobotLogMs = 0;
    unsigned long lastEnvironmentSampleMs = 0;
    bool hasLoggedEnvironment = false;

    bool ensureHeader(const char* path, const char* header);
    bool appendEnvironment(const EnvironmentalReading& reading);
    bool appendRobot(const TelemetrySnapshot& reading);
};
