#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEXT_MODELFILE="$SCRIPT_DIR/models/Modelfile"
VISION_MODELFILE="$SCRIPT_DIR/models/Modelfile.llava"
TEXT_BASE_MODEL="qwen3:8b"
VISION_BASE_MODEL="llava:7b"
TEXT_CUSTOM_MODEL="ergeffix-analyst:latest"
VISION_CUSTOM_MODEL="ergeffix-vision:latest"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed or is not on PATH." >&2
  echo "Install it with:" >&2
  echo "  curl -fsSL https://ollama.com/install.sh | sh" >&2
  exit 1
fi

if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Starting Ollama..."
  nohup ollama serve >/tmp/ollama.log 2>&1 &

  for _ in {1..30}; do
    if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Ollama failed to start. Check /tmp/ollama.log" >&2
  exit 1
fi

for model_file in "$TEXT_MODELFILE" "$VISION_MODELFILE"; do
  if [[ ! -f "$model_file" ]]; then
    echo "Missing Modelfile: $model_file" >&2
    exit 1
  fi
done

echo "Pulling Qwen3 8B text base: $TEXT_BASE_MODEL"
ollama pull "$TEXT_BASE_MODEL"
echo "Pulling LLaVA 7B vision base: $VISION_BASE_MODEL"
ollama pull "$VISION_BASE_MODEL"

echo "Creating Ergeffix text analyst: $TEXT_CUSTOM_MODEL"
ollama create "$TEXT_CUSTOM_MODEL" -f "$TEXT_MODELFILE"
echo "Creating Ergeffix vision analyst: $VISION_CUSTOM_MODEL"
ollama create "$VISION_CUSTOM_MODEL" -f "$VISION_MODELFILE"

echo "Models ready:"
echo "  Text:  $TEXT_CUSTOM_MODEL (from $TEXT_BASE_MODEL)"
echo "  Vision: $VISION_CUSTOM_MODEL (from $VISION_BASE_MODEL)"
echo "These models require several gigabytes of disk space and runtime memory."
