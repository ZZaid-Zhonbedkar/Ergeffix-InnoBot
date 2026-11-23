Ergeffix/
│
├── firmware/
│   ├── arduino_uno/
│   │   ├── platformio.ini
│   │   ├── include/
│   │   │   └── RobotPins.h
│   │   └── src/
│   │       ├── main.cpp
│   │       ├── MotorDriver.cpp
│   │       ├── LineFollower.cpp
│   │       ├── ObstacleAvoidance.cpp
│   │       └── SerialProtocol.cpp
│   │
│   ├── esp32/
│   │   ├── platformio.ini
│   │   ├── include/
│   │   │   └── BoardPins.h
│   │   └── src/
│   │       ├── main.cpp
│   │       ├── SensorManager.cpp
│   │       ├── StorageManager.cpp
│   │       ├── RtcManager.cpp
│   │       ├── WebServerManager.cpp
│   │       └── UnoLink.cpp
│   │
│   └── esp32_cam/
│
├── backend/
│   ├── Cargo.toml
│   └── crates/
│       ├── telemetry_core/
│       ├── storage_engine/
│       ├── analytics_engine/
│       └── api_server/
│
├── python/
│   ├── services/
│   │   └── ingestion/
│   ├── analytics/
│   ├── mcp_server/
│   ├── ai/
│   └── reporting/
│
├── desktop/
│   ├── main.py
│   ├── app/
│   ├── views/
│   └── widgets/
│
├── notebooks/
├── models/
│   └── Modelfile
├── data/
├── tests/
├── docs/
├── pyproject.toml
└── README.md