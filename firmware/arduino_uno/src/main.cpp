#include <Arduino.h>
#include <ctype.h>
#include <DHT.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "RobotPins.h"

// ESP32-independent Uno fallback firmware. Serial is USB diagnostics/control.
constexpr uint8_t MAX_SPEED = 180;
constexpr uint16_t SAMPLE_PERIOD_MS = 250;
constexpr uint16_t ENVIRONMENT_PERIOD_MS = 2500;

char inputBuffer[48];
uint8_t inputLength = 0;
unsigned long lastCommandMs = 0;
unsigned long manualMotionDurationMs = 500;
unsigned long lastSampleMs = 0;
unsigned long lastEnvironmentMs = 0;
unsigned long lastPrintMs = 0;
int leftSpeed = 0;
int rightSpeed = 0;
int ldrAdc = 0;
float temperatureC = NAN;
float humidityPercent = NAN;
bool moving = false;
bool jsonMode = false;
DHT dht(DHT_DATA_PIN, DHT22);

const char* GREEN = "\033[32m";
const char* RED = "\033[31m";
const char* CYAN = "\033[36m";
const char* RESET = "\033[0m";

void setMotor(uint8_t pwm, uint8_t in1, uint8_t in2, int speed)
{
    speed = constrain(speed, -255, 255);
    digitalWrite(in1, speed > 0 ? HIGH : LOW);
    digitalWrite(in2, speed < 0 ? HIGH : LOW);
    analogWrite(pwm, abs(speed));
}

void drive(int left, int right)
{
    leftSpeed = constrain(left, -MAX_SPEED, MAX_SPEED);
    rightSpeed = constrain(right, -MAX_SPEED, MAX_SPEED);
    setMotor(MOTOR_LEFT_PWM, MOTOR_LEFT_IN1, MOTOR_LEFT_IN2, leftSpeed);
    setMotor(MOTOR_RIGHT_PWM, MOTOR_RIGHT_IN1, MOTOR_RIGHT_IN2, rightSpeed);
    moving = leftSpeed != 0 || rightSpeed != 0;
}

void stopRobot(const __FlashStringHelper* reason)
{
    drive(0, 0);
    Serial.print(RED);
    Serial.print(F("STOP | "));
    Serial.print(reason);
    Serial.println(RESET);
}

void printTelemetry()
{
    if (jsonMode)
    {
        Serial.print(F("{\"type\":\"telemetry\",\"uptime_ms\":"));
        Serial.print(millis());
        Serial.print(F(",\"temperature_c\":"));
        if (isnan(temperatureC)) Serial.print(F("null")); else Serial.print(temperatureC, 1);
        Serial.print(F(",\"humidity_percent\":"));
        if (isnan(humidityPercent)) Serial.print(F("null")); else Serial.print(humidityPercent, 1);
        Serial.print(F(",\"ldr_adc\":")); Serial.print(ldrAdc);
        Serial.print(F(",\"motor_moving\":"));
        Serial.print(moving ? F("true") : F("false"));
        Serial.println(F("}"));
        return;
    }

    Serial.print(CYAN);
    Serial.print(F("[ERGEFFIX UNO] "));
    Serial.print(RESET);
    Serial.print(F("t=")); Serial.print(millis() / 1000UL); Serial.print(F("s  "));
    Serial.print(F("TEMP "));
    if (isnan(temperatureC)) Serial.print(F("--")); else { Serial.print(temperatureC, 1); Serial.print(F(" C")); }
    Serial.print(F("  HUM "));
    if (isnan(humidityPercent)) Serial.print(F("--")); else { Serial.print(humidityPercent, 0); Serial.print('%'); }
    Serial.print(F("  LDR ")); Serial.print(ldrAdc);
    Serial.print(F("  |  MOTORS "));
    Serial.print(moving ? F("ON") : F("OFF"));
    Serial.println();
}

void updateSensors()
{
    const unsigned long now = millis();
    if (now - lastSampleMs >= SAMPLE_PERIOD_MS)
    {
        lastSampleMs = now;
        ldrAdc = analogRead(LDR_ANALOG_PIN);
    }

    if (now - lastEnvironmentMs >= ENVIRONMENT_PERIOD_MS)
    {
        lastEnvironmentMs = now;
        temperatureC = dht.readTemperature();
        humidityPercent = dht.readHumidity();
    }
}

void printHelp()
{
    Serial.println(F("Commands: F [speed] [ms], B [speed] [ms], L [speed] [ms], R [speed] [ms], STOP, FORMAT ANSI|JSON, STATUS?, HELP"));
    Serial.println(F("Drive commands are timed (default 500 ms, max 5000 ms). No obstacle sensor interlock; operate with supervision."));
}

void handleCommand(char* command)
{
    while (*command == ' ') ++command;
    if (*command == '\0') return;

    char* token = strtok(command, " ");
    if (!token) return;
    for (char* p = token; *p; ++p) *p = toupper(*p);

    if (!strcmp(token, "STOP")) { stopRobot(F("USER")); return; }
    if (!strcmp(token, "HELP")) { printHelp(); return; }
    if (!strcmp(token, "STATUS?")) { printTelemetry(); return; }
    if (!strcmp(token, "FORMAT"))
    {
        char* format = strtok(nullptr, " ");
        if (format && (!strcmp(format, "JSON") || !strcmp(format, "json"))) jsonMode = true;
        else jsonMode = false;
        Serial.println(jsonMode ? F("Telemetry format: JSON lines") : F("Telemetry format: ANSI console"));
        return;
    }
    int requestedSpeed = MAX_SPEED;
    unsigned long durationMs = 500;
    char* speedToken = strtok(nullptr, " ");
    char* durationToken = strtok(nullptr, " ");
    if (speedToken) requestedSpeed = constrain(atoi(speedToken), 0, MAX_SPEED);
    if (durationToken) durationMs = constrain(atol(durationToken), 100UL, 5000UL);

    int left = 0, right = 0;
    if (!strcmp(token, "F")) left = right = requestedSpeed;
    else if (!strcmp(token, "B")) left = right = -requestedSpeed;
    else if (!strcmp(token, "L")) { left = -requestedSpeed; right = requestedSpeed; }
    else if (!strcmp(token, "R")) { left = requestedSpeed; right = -requestedSpeed; }
    else { Serial.println(F("Unknown command. Send HELP.")); return; }

    drive(left, right);
    lastCommandMs = millis();
    manualMotionDurationMs = durationMs;
    Serial.print(GREEN); Serial.print(F("Drive accepted for ")); Serial.print(durationMs); Serial.print(F(" ms")); Serial.println(RESET);
}

void readSerialCommands()
{
    while (Serial.available() > 0)
    {
        const char ch = static_cast<char>(Serial.read());
        if (ch == '\r') continue;
        if (ch == '\n')
        {
            inputBuffer[inputLength] = '\0';
            handleCommand(inputBuffer);
            inputLength = 0;
            continue;
        }
        if (inputLength < sizeof(inputBuffer) - 1) inputBuffer[inputLength++] = ch;
        else { inputLength = 0; Serial.println(F("Input too long; discarded.")); }
    }
}

void setup()
{
    pinMode(MOTOR_LEFT_PWM, OUTPUT); pinMode(MOTOR_LEFT_IN1, OUTPUT); pinMode(MOTOR_LEFT_IN2, OUTPUT);
    pinMode(MOTOR_RIGHT_PWM, OUTPUT); pinMode(MOTOR_RIGHT_IN1, OUTPUT); pinMode(MOTOR_RIGHT_IN2, OUTPUT);
    pinMode(LDR_ANALOG_PIN, INPUT);
    dht.begin();
    Serial.begin(115200);
    drive(0, 0);
    delay(250);
    Serial.println(F("\033[2J\033[H\033[1;36mERGEFFIX ENVIROVER | ARDUINO UNO CONTROLLER\033[0m"));
    Serial.println(F("Boot-safe: motors stopped. Serial 115200 baud."));
    Serial.println(F("Sensors: DHT22 on D2, LDR voltage-divider output on A3."));
    printHelp();
}

void loop()
{
    readSerialCommands();
    updateSensors();
    if (moving && millis() - lastCommandMs >= manualMotionDurationMs)
        stopRobot(F("COMMAND TIMEOUT"));

    if (millis() - lastPrintMs >= 500)
    {
        lastPrintMs = millis();
        printTelemetry();
    }
}
