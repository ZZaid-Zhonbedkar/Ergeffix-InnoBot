#include "Esp32Sensors.h"

Esp32Sensors::Esp32Sensors()
    : dht(DHT_PIN, DHT11)
{
}

void Esp32Sensors::begin()
{
    pinMode(LDR_PIN, INPUT);

    // ESP32 ADC returns values from 0 to 4095.
    analogReadResolution(12);
    analogSetPinAttenuation(LDR_PIN, ADC_11db);

    dht.begin();

    latest = EnvironmentalReading{};
    lastSampleMs = millis();
    hasSampled = false;
}

void Esp32Sensors::update()
{
    const unsigned long now = millis();

    if (hasSampled &&
        now - lastSampleMs < SAMPLE_INTERVAL_MS)
    {
        return;
    }

    lastSampleMs = now;
    hasSampled = true;

    // DHT11 is relatively slow; sample no more often
    // than the configured 2.5-second interval.
    const float humidity = dht.readHumidity();
    const float temperature = dht.readTemperature();

    latest.humidityValid =
        !isnan(humidity) &&
        humidity >= 0.0f &&
        humidity <= 100.0f;

    latest.temperatureValid =
        !isnan(temperature) &&
        temperature >= -20.0f &&
        temperature <= 80.0f;

    if (latest.humidityValid)
    {
        latest.humidityPercent = humidity;
    }

    if (latest.temperatureValid)
    {
        latest.temperatureC = temperature;
    }

    latest.ldrRaw = analogRead(LDR_PIN);

    latest.ldrAdcPercent =
        (static_cast<float>(latest.ldrRaw) / 4095.0f) * 100.0f;

    latest.sampledAtMs = millis();
}

const EnvironmentalReading& Esp32Sensors::reading() const
{
    return latest;
}

