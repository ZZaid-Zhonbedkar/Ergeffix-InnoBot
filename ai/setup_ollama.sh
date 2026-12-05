#!/usr/bin/env bash
set -euo pipefail

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed or is not on PATH." >&2
  exit 1
fi

ollama pull qwen:latest
ollama create ergeffix-analyst:latest -f "$(dirname "$0")/Modelfile"

echo "Ergeffix Analyst model is ready: ergeffix-analyst:latest"
