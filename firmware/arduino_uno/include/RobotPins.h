#pragma once

#include <Arduino.h>

// Arduino Uno fallback wiring: L298N and environmental sensors only.
constexpr uint8_t MOTOR_LEFT_PWM = 5;   // L298N ENA (remove ENA jumper)
constexpr uint8_t MOTOR_LEFT_IN1 = 7;
constexpr uint8_t MOTOR_LEFT_IN2 = 8;
constexpr uint8_t MOTOR_RIGHT_PWM = 6;  // L298N ENB (remove ENB jumper)
constexpr uint8_t MOTOR_RIGHT_IN1 = 9;
constexpr uint8_t MOTOR_RIGHT_IN2 = 10;

// Environmental sensors moved from the failed ESP32 to remaining Uno pins.
constexpr uint8_t DHT_DATA_PIN = 2;
constexpr uint8_t LDR_ANALOG_PIN = A3;
