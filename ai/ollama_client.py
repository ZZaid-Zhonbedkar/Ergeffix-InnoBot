"""Client for the local Ergeffix Analyst Ollama model."""

import requests

from ai.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT_SECONDS,
)

SYSTEM_PROMPT = """
You are Ergeffix Analyst, the local AI analysis assistant for the Ergeffix robot.

You analyze sensor data, telemetry, logs, trends, and energy-efficiency
opportunities. Distinguish measured data from simulated data and estimates.

You do not automatically have access to live sensors. Only claim access to
data that a connected tool actually provides. Never invent measurements.

You are an analysis assistant, not a motor controller. Never bypass robot
safety protections. Explain uncertainty and recommend safe tests.

For sensor analysis, organize your response into:
1. Summary
2. Observations and evidence
3. Anomalies or risks
4. Possible explanations
5. Efficiency opportunities
6. Recommended next tests
"""


class OllamaClient:
    """Send chat requests to a local Ollama model."""

    def __init__(self):
        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = OLLAMA_MODEL
        self.timeout = OLLAMA_TIMEOUT_SECONDS

    def chat(self, messages, temperature=0.2):
        """Send a list of chat messages and return the assistant response."""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                *messages,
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
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            result = response.json()

        except requests.exceptions.ConnectionError as exc:
            raise RuntimeError(
                "Cannot connect to Ollama. Check that Ollama is running."
            ) from exc

        except requests.exceptions.Timeout as exc:
            raise RuntimeError(
                f"Ollama did not respond within {self.timeout} seconds."
            ) from exc

        except requests.exceptions.HTTPError as exc:
            try:
                details = response.json().get("error", str(exc))
            except ValueError:
                details = str(exc)

            raise RuntimeError(f"Ollama request failed: {details}") from exc

        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"Ollama request failed: {exc}") from exc

        content = result.get("message", {}).get("content", "").strip()

        if not content:
            raise RuntimeError(
                "Ollama returned an empty response. "
                "Check the model output and try again."
            )

        return content

    def ask(self, prompt):
        """Ask a single question using the Ergeffix system instructions."""
        return self.chat([
            {"role": "user", "content": prompt},
        ])

    def check_health(self):
        """Verify that Ollama is reachable and the configured model exists."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5,
            )
            response.raise_for_status()
            models = response.json().get("models", [])
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(
                "Ollama is not reachable. Run bash ai/setup_ollama.sh."
            ) from exc

        names = {
            model.get("name", "")
            for model in models
            if isinstance(model, dict)
        }
        if self.model not in names:
            raise RuntimeError(
                f"Model '{self.model}' is missing. Run bash ai/setup_ollama.sh."
            )

        return True
