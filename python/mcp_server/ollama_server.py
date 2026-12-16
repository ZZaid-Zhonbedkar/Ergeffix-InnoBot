"""Ergeffix MCP server for local Ollama text and vision models."""

from __future__ import annotations

import base64
import os
import sqlite3
from pathlib import Path
from typing import Any

import requests
from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "data" / "ergeffix.db"
OLLAMA_URL = os.getenv("ERGEFFIX_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
TEXT_MODEL = os.getenv("ERGEFFIX_QWEN_MODEL", "ergeffix-analyst:latest")
VISION_MODEL = os.getenv("ERGEFFIX_LLAVA_MODEL", "ergeffix-vision:latest")

mcp = FastMCP("Ergeffix Ollama")

TEXT_SAFETY_PROMPT = """You are Ergeffix Environmental Analyst.
Use only supplied measurements and image evidence. Never invent readings.
Identify uncertainty and distinguish measured, estimated, and not observed values.
Return concise engineering findings with evidence, risks, actions, and next tests.
For possible smoke, fire, extreme heat, or exposed electrical danger, label it
CRITICAL SAFETY ALERT and require immediate human verification and appropriate emergency action.
Never claim direct appliance electrical efficiency unless measured input and output power is supplied.
"""

VISION_PROMPT = """Analyze this Ergeffix room/appliance image for:
1. appliance and visible model identity
2. BEE/star-rating label or sticker text when visible
3. natural versus artificial lighting
4. occupancy evidence
5. dampness, condensation, mould, or local moisture risk
6. smoke, flame, extreme heat discoloration, damaged insulation, or unsafe power connections
7. visible objects and room context

Return evidence-based observations and explicitly mark anything not visible or uncertain.
Do not claim a fire or defect from low-resolution or ambiguous evidence.
If severe fire or electrical hazard is visible, begin with CRITICAL SAFETY ALERT.
"""


def request_json(method: str, path: str, payload: dict[str, Any] | None = None, timeout: int = 120) -> dict[str, Any]:
    response = requests.request(method, f"{OLLAMA_URL}{path}", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


@mcp.tool()
def ollama_status() -> dict[str, Any]:
    """Check local Ollama connectivity and list available models."""
    try:
        result = request_json("GET", "/api/tags", timeout=5)
        models = [model.get("name", "") for model in result.get("models", [])]
        return {"running": True, "url": OLLAMA_URL, "models": models, "text_model": TEXT_MODEL, "vision_model": VISION_MODEL}
    except requests.exceptions.RequestException as exc:
        return {"running": False, "url": OLLAMA_URL, "error": str(exc), "text_model": TEXT_MODEL, "vision_model": VISION_MODEL}


@mcp.tool()
def ask_text_model(prompt: str, temperature: float = 0.2) -> dict[str, Any]:
    """Send a structured text question to the configured Qwen text model."""
    temperature = max(0.0, min(temperature, 1.0))
    payload = {
        "model": TEXT_MODEL,
        "messages": [
            {"role": "system", "content": TEXT_SAFETY_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "think": False,
        "keep_alive": "2m",
        "options": {
            "temperature": temperature,
            "top_p": 0.8,
            "top_k": 20,
            "num_ctx": 4096,
            "num_predict": 600,
            "num_batch": 128,
            "repeat_penalty": 1.05,
        },
    }
    try:
        result = request_json("POST", "/api/chat", payload, timeout=180)
        content = result.get("message", {}).get("content", "").strip()
        return {"model": TEXT_MODEL, "answer": content, "done": result.get("done", False)}
    except requests.exceptions.RequestException as exc:
        return {"model": TEXT_MODEL, "error": str(exc), "answer": ""}


@mcp.tool()
def analyze_capture(capture_id: int, question: str | None = None) -> dict[str, Any]:
    """Analyze a stored capture with LLaVA using an optional specific question."""
    if not DATABASE_PATH.exists():
        return {"error": f"Database not found: {DATABASE_PATH}", "answer": ""}

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    row = connection.execute("SELECT * FROM camera_captures WHERE id = ?", (capture_id,)).fetchone()
    connection.close()
    if not row:
        return {"error": f"Capture {capture_id} not found", "answer": ""}

    image_path = PROJECT_ROOT / row["image_path"]
    if not image_path.is_file():
        return {"error": f"Image file not found: {image_path}", "answer": ""}

    extra_question = (question or "Analyze this image for all relevant Ergeffix questions.").strip()
    prompt = f"{VISION_PROMPT}\n\nCapture metadata:\ncamera_id={row['camera_id']}\narea={row['area']}\ncategory={row['category']}\nlighting={row['lighting']}\n\nSpecific question:\n{extra_question}"

    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    payload = {
        "model": VISION_MODEL,
        "messages": [{"role": "user", "content": prompt, "images": [encoded]}],
        "stream": False,
        "keep_alive": "2m",
        "options": {
            "temperature": 0.1,
            "top_p": 0.8,
            "num_ctx": 4096,
            "num_predict": 512,
            "num_batch": 128,
            "repeat_penalty": 1.05,
        },
    }

    try:
        result = request_json("POST", "/api/chat", payload, timeout=180)
        content = result.get("message", {}).get("content", "").strip()
        return {
            "model": VISION_MODEL,
            "capture_id": capture_id,
            "image_path": str(image_path),
            "answer": content,
            "metadata": dict(row),
        }
    except requests.exceptions.RequestException as exc:
        return {"model": VISION_MODEL, "capture_id": capture_id, "error": str(exc), "answer": ""}


@mcp.tool()
def analyze_zone_sensor_state(zone: str, readings: dict[str, Any], question: str | None = None) -> dict[str, Any]:
    """Ask Qwen to assess comfort, humidity, efficiency, or heating/cooling for supplied zone readings."""
    prompt = f"""Analyze zone `{zone}` using these supplied readings:
{readings}

Answer the following question or assess the full zone:
{question or 'Assess comfort, heating/cooling need, humidity/dampness risk, lighting efficiency, occupancy actions, and an aggregate environment efficiency index.'}

Structure the answer as:
1. Summary
2. Measured evidence
3. Risks and anomalies
4. Possible explanations
5. Recommended actions
6. Recommended next tests

State all limitations and do not infer measurements that are absent."""
    return ask_text_model(prompt)


@mcp.tool()
def analysis_prompts() -> dict[str, Any]:
    """Return the standard Ergeffix text and vision question set."""
    return {
        "text_questions": [
            "Given current ambient temperature and humidity, is the zone within its comfort range and does it need heating or cooling?",
            "Compare the appliance's measured thermal profile and any measured power data with its expected BEE rating.",
            "Assess relative humidity, condensation/dampness risk, and equipment moisture risk.",
            "Identify the appliance and load its typical baseline specifications, clearly separating estimates from manufacturer data.",
            "Compare natural-light availability with task requirements and recommend whether artificial lighting is needed.",
            "Using LDR and room-state information, estimate the safe percentage reduction in artificial lighting power.",
            "If the room is unoccupied but lighting is active, recommend zone-level switching actions.",
            "Compute an aggregate environment efficiency index only from supplied temperature, humidity, lighting, and energy inputs.",
        ],
        "vision_questions": [
            "Is there visible smoke, flame, extreme heat discoloration, or unsafe electrical connection near the appliance?",
            "Can the appliance type and model or BEE star-rating sticker be identified from the frame?",
            "Is localised dampness, condensation, or mould accumulation visible?",
            "Can natural versus artificial lighting and room occupancy be identified?",
        ],
        "models": {"text": TEXT_MODEL, "vision": VISION_MODEL},
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
