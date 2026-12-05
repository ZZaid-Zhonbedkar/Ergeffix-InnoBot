"""Runtime configuration for Ergeffix AI diagnostics."""

import os

OLLAMA_BASE_URL = os.getenv("ERGEFFIX_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("ERGEFFIX_OLLAMA_MODEL", "ergeffix-analyst:latest")
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("ERGEFFIX_OLLAMA_TIMEOUT", "120"))

# ESP32 SoftAP defaults to 192.168.4.1. Override when using another network.
ROBOT_API_URL = os.getenv("ERGEFFIX_ROBOT_API_URL", "http://192.168.4.1")

# AI is intentionally read-only.
AI_CAN_CONTROL_MOTORS = False
