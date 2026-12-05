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

## Rust capture database APIs

The Rust backend is available on port `8780` and stores captures in `data/ergeffix.db`:

- `POST /api/camera/{camera_id}/upload` — upload a JPEG with capture headers.
- `GET /api/camera/captures` — list recent persisted camera captures.
- `GET /api/camera/{camera_id}/latest.jpg` — serve the latest JPEG.
- `POST /api/sensor/upload` — persist temperature, humidity, lux, distance, or raw sensor JSON.
- `GET /api/sensor/readings` — list recent persisted sensor readings.
- `GET|POST /api/camera/{camera_id}/command` — fetch or set capture commands.
- `GET /camera` — open the camera operations dashboard.

Run with:

```sh
cargo run --manifest-path backend/Cargo.toml
```

## License

Ergeffix is Copyright (C) 2026 Zaid Zhonbedkar and is licensed under the GNU General Public License version 3 or later. See `LICENSE` for the complete license text.
