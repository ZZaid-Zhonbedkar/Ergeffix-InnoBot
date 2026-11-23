# Ergeffix

Ergeffix is a dual-controller robot project with Arduino Uno motor/sensor control, ESP32 Wi-Fi dashboard and telemetry, SD logging, and a read-only Ollama analysis component.

## Firmware

- `firmware/arduino_uno`: motor driver, line sensors, ultrasonic obstacle checks, UART protocol, and local line-follow controller.
- `firmware/esp32`: Wi-Fi dashboard/API, UART bridge, environmental sensors, and SD logging.

See [`docs/FIRMWARE_CORRECTION_NOTES.md`](docs/FIRMWARE_CORRECTION_NOTES.md) before flashing. It documents calibration assumptions, wiring, build commands, and safety checks.

## AI analysis

The Ollama component is read-only. It fetches `/api/status`, `/api/environment`, and `/api/telemetry` from the ESP32 and produces a local analysis report. Configure `ERGEFFIX_ROBOT_API_URL`, `ERGEFFIX_OLLAMA_URL`, and `ERGEFFIX_OLLAMA_MODEL` as needed.

Create the custom model with `bash ai/setup_ollama.sh` (the script pulls the base model and creates `ergeffix-analyst:latest`).

## Safety and validation

The Uno independently enforces heartbeat, fresh ultrasonic distance, clear-path status, and motor-speed bounds. The initial line follower assumes a dark-line-low sensor polarity and ADC threshold of 500; these are calibration defaults, not verified hardware facts. Validate sensor readings and motor directions before a floor test.
