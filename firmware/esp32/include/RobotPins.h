#pragma once

#include <Arduino.h>

// Consolidated ESP32-only robot pin assignments.
// The Arduino Uno and inter-controller UART have been removed.

constexpr uint8_t MOTOR_LEFT_PWM  = 25;
constexpr uint8_t MOTOR_LEFT_IN1  = 26;
constexpr uint8_t MOTOR_LEFT_IN2  = 27;

constexpr uint8_t MOTOR_RIGHT_PWM = 32;
constexpr uint8_t MOTOR_RIGHT_IN1 = 33;
constexpr uint8_t MOTOR_RIGHT_IN2 = 14;

constexpr uint8_t LINE_LEFT_PIN   = 36;
constexpr uint8_t LINE_CENTER_PIN = 39;
constexpr uint8_t LINE_RIGHT_PIN  = 35;

constexpr uint8_t ULTRASONIC_TRIG_PIN = 22;
constexpr uint8_t ULTRASONIC_ECHO_PIN = 21;

constexpr uint8_t DHT_PIN = 15;
constexpr uint8_t LDR_PIN = 34;

constexpr uint8_t SD_CS_PIN = 5;
constexpr uint8_t SD_SCK_PIN = 18;
constexpr uint8_t SD_MISO_PIN = 19;
constexpr uint8_t SD_MOSI_PIN = 23;
