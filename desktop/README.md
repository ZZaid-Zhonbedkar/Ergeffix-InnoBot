# Ergeffix PySide6 desktop

Run the offline desktop console from the project root:

```sh
venv/bin/python desktop/main.py
```

Install dependencies:

```sh
venv/bin/python -m pip install -r desktop/requirements.txt
```

The dashboard reads `data/ergeffix.db` for sensor readings and camera metadata, loads the latest JPEG, and polls local Ollama at `127.0.0.1:11434` for AI availability.

The AI chat panel remains offline until Ollama and the Qwen/LLaVA models are installed. Sensor analysis and image display do not depend on internet access.
