# Build and validation status for this correction pass

| Check | Result |
|---|---|
| Python tests | PASS — 14 tests, 6 subtests |
| Python bytecode compilation | PASS |
| Ollama setup shell syntax | PASS |
| Arduino Uno PlatformIO build | NOT RUN — PlatformIO Core/toolchain is unavailable in this environment |
| ESP32 PlatformIO build | NOT RUN — PlatformIO Core/toolchain is unavailable in this environment |
| UART bench test | NOT RUN |
| Sensor calibration | NOT RUN |
| Motor direction / current test | NOT RUN |
| Physical robot navigation | NOT RUN |

The `.pio` directories and old compiled outputs are excluded from the corrected source archive so that stale binaries cannot be mistaken for the new source. Rebuild both firmware targets using the commands in `FIRMWARE_CORRECTION_NOTES.md` before uploading.

## Known calibration / design constraints

1. Line sensor polarity and threshold are unverified; current defaults are `LINE_THRESHOLD = 500` and `LINE_DARK_IS_LOW = true`.
2. The single front ultrasonic sensor supports stop-on-obstacle protection, not reliable route-around-obstacle planning.
3. Motor polarity and actual L298N wiring are not verifiable from the source archive.
4. The Uno-to-ESP32 TX path requires 5 V-to-3.3 V level shifting.
5. The current firmware uses conservative software PWM values, but actual motor speed depends on the motor, battery, driver, and chassis.
