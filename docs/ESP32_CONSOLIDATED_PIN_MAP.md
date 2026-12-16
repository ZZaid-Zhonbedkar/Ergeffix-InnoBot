# Ergeffix Consolidated ESP32 Pin Map

The Arduino Uno is no longer used. The main ESP32 owns all environmental, motor, line, and obstacle functions.

## Robot and environmental I/O

| Function | ESP32 GPIO | Interface / notes |
|---|---:|---|
| DHT22 data | 15 | 1-wire; 3.3 V supply, external pull-up |
| LDR output | 34 | ADC1 input-only; 12-bit 0–4095 |
| Left motor PWM | 25 | L298N left enable/PWM |
| Left motor IN1 | 26 | L298N direction |
| Left motor IN2 | 27 | L298N direction |
| Right motor PWM | 32 | L298N right enable/PWM |
| Right motor IN1 | 33 | L298N direction |
| Right motor IN2 | 14 | L298N direction |
| Left line sensor | 36 | ADC1 input; line threshold 2050 at 12-bit |
| Centre line sensor | 39 | ADC1 input; line threshold 2050 at 12-bit |
| Right line sensor | 35 | ADC1 input; line threshold 2050 at 12-bit |
| HC-SR04 trigger | 22 | 3.3 V-compatible output |
| HC-SR04 echo | 21 | Use a divider/resistor protection for 5 V echo |

## SD card SPI

| Function | ESP32 GPIO |
|---|---:|
| SD CS | 5 |
| SD SCK | 18 |
| SD MISO | 19 |
| SD MOSI | 23 |

## Hardware rules

- Share ground across the ESP32, L298N, sensors, and SD module.
- Do not power motors from the ESP32 3.3 V or 5 V pins.
- Use a common, adequately rated motor supply and common ground.
- Never connect 5 V sensor output directly to ESP32 GPIO.
- The HC-SR04 echo is 5 V and must be level shifted or divided.
- DHT22 data must be 3.3 V logic with the correct pull-up resistor.
- GPIO34–39 are input-only on the ESP32; the line sensors and LDR use suitable ADC pins.

## Consolidated motion safety

- Manual movement is safety-gated and automatically stops after the command timeout.
- Autonomous line following requires a fresh ultrasonic reading below 300 ms and a CLEAR obstacle state.
- Lost line patterns stop rather than guessing a direction.
- Invalid, stale, or out-of-range obstacle readings stop the motors.
