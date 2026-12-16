# Ergeffix

Ergeffix is an environmental sensing and robotic capture project built around one ESP32 main controller, a Rust data server, Python analysis tools, and an optional desktop interface.

The Arduino Uno and all Uno-to-ESP32 serial firmware have been removed. The ESP32 now owns motor, line, ultrasonic, DHT22, LDR, SD-card, Wi-Fi, and HTTP functions.

## License

Copyright (C) 2026 Zaid Zhonbedkar.

Ergeffix is licensed under the **GNU General Public License v3 or later**. See [`LICENSE`](LICENSE).

## Project components

- `firmware/esp32/`: main ESP32 PlatformIO firmware
- `firmware/esp32_cam/`: optional ESP32-CAM firmware; requires a separate programmer or pre-flashed OTA-capable board
- `backend/`: Rust/Axum data server, SQLite database, capture dashboard, and sensor/camera APIs
- `python/mcp_server/`: local MCP database and Ollama tools
- `ai/`: Ollama model setup and analysis scripts
- `desktop/`: optional PySide6 desktop application
- `notebooks/`: sensor, camera, and AI analysis notebooks
- `docs/`: wiring, pin, and validation documentation

## Start the Rust data server

Requirements:

- Rust and Cargo
- Linux, macOS, or Windows

From the repository root:

```sh
cargo run --manifest-path backend/Cargo.toml
```

The server listens on port `8780`:

- Root: `http://localhost:8780/`
- Health: `http://localhost:8780/health`
- Camera dashboard: `http://localhost:8780/camera`
- Status API: `http://localhost:8780/api/status`
- Captures: `http://localhost:8780/api/camera/captures`
- Sensor readings: `http://localhost:8780/api/sensor/readings`

Use `http://<computer-ip>:8780/camera` from another device on the same network.

Generated database and capture files are stored below `data/`.

## Start the ESP32 robot firmware

Open `firmware/esp32` in VS Code with the PlatformIO extension.

PlatformIO actions:

1. Build.
2. Upload to the main ESP32.
3. Open the Serial Monitor at `115200` baud.

Follow [`docs/ESP32_CONSOLIDATED_PIN_MAP.md`](docs/ESP32_CONSOLIDATED_PIN_MAP.md). The ESP32 starts an access point named `Ergeffix-Robot`. Open `http://192.168.4.1` to use its dashboard.

Safety:

- Keep motors lifted until direction is confirmed.
- Use a separate motor supply with common ground.
- Never power motors from ESP32 3.3 V.
- Level shift or divide 5 V sensor outputs before ESP32 GPIO inputs.

## Start the Python environment

Create and activate a virtual environment:

```sh
python3 -m venv venv
source venv/bin/activate
python -m pip install -U pip
python -m pip install -r python/mcp_server/requirements.txt
python -m pip install -r desktop/requirements.txt
```

Run tests:

```sh
pytest
```

## Start desktop application

```sh
source venv/bin/activate
python desktop/main.py
```

## Optional Ollama analysis

Ergeffix provides two local Ollama profiles: `ergeffix-analyst:latest` based on
Qwen3 8B for text and sensor analysis, and `ergeffix-vision:latest` based on
LLaVA 7B for image analysis. Their complete profiles are in
`ai/models/Modelfile` and `ai/models/Modelfile.llava`.

Both base models are several gigabytes. Check free disk and system/GPU memory
before installation; 8B/7B models are not suitable for every 4 GB machine.
Inference is configured with a 4096-token context and a two-minute keep-alive.

Install Ollama, then run:

```sh
bash ai/setup_ollama.sh
source venv/bin/activate
python ai/assistant.py
```

The setup script starts Ollama if it is not already running. If the Ollama
service is already active, the script reuses it.

Test the model:

```sh
source venv/bin/activate
python ai/tests/test_qwen3.py
```

Optional environment variables:

- `ERGEFFIX_ROBOT_API_URL`
- `ERGEFFIX_OLLAMA_URL`
- `ERGEFFIX_OLLAMA_MODEL`
- `ERGEFFIX_QWEN_MODEL` (MCP text model)
- `ERGEFFIX_LLAVA_MODEL` (MCP image model)
- `ERGEFFIX_OLLAMA_TIMEOUT`

## Camera alternatives

The ESP32-CAM is optional. A phone, USB webcam, IP camera, or another network camera can upload JPEG images to:

```text
POST /api/camera/<camera-id>/upload
```

Send these optional headers:

```text
X-Capture-Area: house/estate area
X-Capture-Category: objects
X-Capture-Lighting: unspecified
Content-Type: image/jpeg
```

## Generated files

Do not commit virtual environments, Rust target output, PlatformIO `.pio` output, SQLite databases, captured images, notebooks' runtime output, or AI report artifacts. The `.gitignore` excludes these generated files.
