#pragma once

#include <Arduino.h>
#include <DHT.h>

struct EnvironmentalReading
{
    bool temperatureValid = false;
    bool humidityValid = false;

    float temperatureC = 0.0f;
    float humidityPercent = 0.0f;

    int ldrRaw = 0;
    float ldrAdcPercent = 0.0f;

    unsigned long sampledAtMs = 0;
};

class Esp32Sensors
{
public:
    Esp32Sensors();

    void begin();
    void update();

    const EnvironmentalReading& reading() const;

private:
    static constexpr uint8_t DHT_PIN = 27;
    static constexpr uint8_t LDR_PIN = 34;

    static constexpr unsigned long SAMPLE_INTERVAL_MS = 2500;

    DHT dht;

    EnvironmentalReading latest;

    unsigned long lastSampleMs = 0;
    bool hasSampled = false;
};