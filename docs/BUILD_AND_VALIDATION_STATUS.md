# Build and validation status

| Check | Result |
|---|---|
| ESP32 PlatformIO build | Build this firmware before upload |
| ESP32-CAM PlatformIO build | Build separately before upload |
| Python tests | Run `pytest -q` |
| Sensor calibration | NOT RUN |
| Motor direction / current test | NOT RUN |
| Physical robot navigation | NOT RUN |

The Arduino Uno firmware, Uno motor test, and ESP32-to-Uno UART bridge are removed. The ESP32 is the only robot motion and robot-sensor controller.

## Known calibration / design constraints

1. Line sensor polarity and threshold require hardware calibration. The ESP32 default is `LINE_THRESHOLD = 2050` with `LINE_DARK_IS_LOW = true`.
2. The front ultrasonic sensor supports stop-on-obstacle protection, not route planning.
3. Motor polarity and actual L298N wiring require verification against the physical chassis.
4. The HC-SR04 echo signal must be divided or level shifted for the ESP32 3.3 V input.
5. Motor speed is limited by software and also depends on the motor, battery, driver, and chassis.

## ESP32 build commands

```sh
cd firmware/esp32
pio run
pio run --target upload
pio device monitor --baud 115200
```
