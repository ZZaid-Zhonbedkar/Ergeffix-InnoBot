#pragma once

#include <Arduino.h>

// L298N motor driver pins
constexpr uint8_t MOTOR_LEFT_PWM  = 5;
constexpr uint8_t MOTOR_LEFT_IN1  = 7;
constexpr uint8_t MOTOR_LEFT_IN2  = 8;

constexpr uint8_t MOTOR_RIGHT_PWM = 6;
constexpr uint8_t MOTOR_RIGHT_IN1 = 9;
constexpr uint8_t MOTOR_RIGHT_IN2 = 10;

constexpr uint8_t ESP32_RX_PIN = 2;
constexpr uint8_t ESP32_TX_PIN = 3;