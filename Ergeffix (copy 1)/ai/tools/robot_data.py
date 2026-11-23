
"""Read-only connector for the Ergeffix robot API."""

from datetime import datetime, timezone

import requests

from ai.config import ROBOT_API_URL


class RobotDataClient:
    """Fetch robot and environmental data without controlling motors."""

    def __init__(self, base_url=None, timeout=5):
        self.base_url = (base_url or ROBOT_API_URL).rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def _get_json(self, endpoint):
        url = f"{self.base_url}{endpoint}"

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

        except requests.exceptions.ConnectionError as exc:
            raise RuntimeError(
                f"Cannot connect to the robot API at {self.base_url}. "
                "Start the simulator or check the ESP32 connection."
            ) from exc

        except requests.exceptions.Timeout as exc:
            raise RuntimeError(
                f"Robot API timed out while requesting {endpoint}."
            ) from exc

        except requests.exceptions.HTTPError as exc:
            raise RuntimeError(
                f"Robot API returned HTTP {response.status_code} "
                f"for {endpoint}."
            ) from exc

        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"Robot API request failed: {exc}") from exc

        except ValueError as exc:
            raise RuntimeError(
                f"Robot API returned invalid JSON for {endpoint}."
            ) from exc

        if not isinstance(data, dict):
            raise RuntimeError(
                f"Robot API returned an unexpected response for {endpoint}."
            )

        return data

    def get_status(self):
        return self._get_json("/api/status")

    def get_environment(self):
        return self._get_json("/api/environment")

    def get_telemetry(self):
        return self._get_json("/api/telemetry")

    def get_snapshot(self):
        """Collect a timestamped snapshot from the available read-only APIs."""
        status = self.get_status()
        environment = self.get_environment()
        telemetry = self.get_telemetry()

        # The firmware uses data_source on /api/status and source on
        # /api/environment; telemetry is nested in /api/status.
        labels = [
            status.get("data_source", status.get("source", "")),
            environment.get("source", ""),
            telemetry.get("source", ""),
        ]
        sources = {str(value).strip().upper() for value in labels if value}

        if any("SIMULAT" in value for value in sources):
            source = "SIMULATED"
        elif sources and all(
            value in {"LIVE", "HARDWARE", "ESP32", "HARDWARE_FIRMWARE", "ESP32_SENSOR_MODULE"}
            for value in sources
        ):
            source = "LIVE"
        else:
            source = "UNKNOWN"

        return {
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "source": source,
            "status": status,
            "environment": environment,
            "telemetry": telemetry,
        }
