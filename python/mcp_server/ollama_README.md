# Ergeffix MCP Ollama server

Provides MCP tools for local Qwen text analysis and LLaVA vision analysis.

## Tools

- `ollama_status`: verify Ollama and list models.
- `ask_text_model`: send a text question to Qwen.
- `analyze_capture`: analyze a SQLite capture image with LLaVA.
- `analyze_zone_sensor_state`: analyze supplied zone engineering readings.
- `analysis_prompts`: return the standard environmental, efficiency, and safety questions.

## Models

Run `bash ai/setup_ollama.sh` from the repository root to pull the base models
and create both Ergeffix profiles:

- Text: `ergeffix-analyst:latest` from `qwen3:8b`.
- Vision: `ergeffix-vision:latest` from `llava:7b`.

The model definitions live in `ai/models/Modelfile` and
`ai/models/Modelfile.llava`. Qwen3 8B and LLaVA 7B are multi-gigabyte models;
check available disk space and RAM/VRAM before pulling. The setup script does
not start both models at once.

Environment variables:

- `ERGEFFIX_OLLAMA_URL` (default `http://127.0.0.1:11434`)
- `ERGEFFIX_QWEN_MODEL` (default `ergeffix-analyst:latest`)
- `ERGEFFIX_LLAVA_MODEL` (default `ergeffix-vision:latest`)

## Safety

Image and text findings are advisory. Fire, smoke, extreme heat, or electrical hazards must be verified immediately by a person and handled with appropriate emergency procedures.
