# Ergeffix firmware audit and correction changelog

## Corrected in this revision

### Arduino Uno
- Added a UART mode command (`MODE:MANUAL` / `MODE:LINE`) with an explicit callback.
- Added local three-sensor line-follow steering at a conservative nominal PWM value.
- Added fail-stop handling for ambiguous/lost line patterns.
- Kept obstacle state, ultrasonic freshness, ESP32 heartbeat, and speed limits as independent Uno-side motion gates.
- STOP and communication timeout callbacks stop motors and leave autonomous mode.

### ESP32
- Replaced the permanently rejecting movement handler with bounded differential-drive requests.
- Added a mode API (`POST /api/mode?mode=manual|line`).
- Changed dashboard controls to press-and-hold; command refresh keeps the Uno watchdog satisfied only while a button is held, and release sends STOP.
- Added a short ESP32-side command lease as a second stop condition.
- Status/control responses now report the configured movement-enable state consistently.

### Ollama connector
- Default robot API endpoint now points to the ESP32 SoftAP address (`192.168.4.1`) rather than the local simulator.
- Added environment-variable overrides for robot API and Ollama settings.
- Source detection now recognizes the actual firmware labels `hardware_firmware` and `esp32_sensor_module`.
- Kept AI motor control disabled; AI is read-only.

## Explicit assumptions requiring hardware confirmation

The source archive does not identify the line sensor module model, dark/light output polarity, or calibrated ADC threshold. The first-pass line follower therefore uses threshold `500` and assumes dark tape reads lower (`LINE_DARK_IS_LOW = true`). These are configuration defaults, not verified facts. The robot stops on ambiguous patterns rather than guessing.

Motor orientation, wheel direction, actual driver wiring, ultrasonic placement, and ESP32/Uno voltage-level adaptation cannot be confirmed from source code alone.

## Verification status

- Python test suite: passed (original tests plus new source-label tests).
- Python syntax compilation: passed.
- PlatformIO firmware builds: not run in this environment because PlatformIO Core is unavailable.
- Physical board, UART, sensor, and motor tests: not run.

Do not interpret source-level checks as confirmation that either firmware binary is ready for an immediate floor test.
