# Ergeffix MCP Ollama server

Provides MCP tools for local Qwen text analysis and LLaVA vision analysis.

## Tools

- `ollama_status`: verify Ollama and list models.
- `ask_text_model`: send a text question to Qwen.
- `analyze_capture`: analyze a SQLite capture image with LLaVA.
- `analyze_zone_sensor_state`: analyze supplied zone engineering readings.
- `analysis_prompts`: return the standard environmental, efficiency, and safety questions.

## Models

Environment variables:

- `ERGEFFIX_OLLAMA_URL` (default `http://127.0.0.1:11434`)
- `ERGEFFIX_QWEN_MODEL` (default `qwen2.5:0.5b`)
- `ERGEFFIX_LLAVA_MODEL` (default `llava:latest`)

## Safety

Image and text findings are advisory. Fire, smoke, extreme heat, or electrical hazards must be verified immediately by a person and handled with appropriate emergency procedures.
