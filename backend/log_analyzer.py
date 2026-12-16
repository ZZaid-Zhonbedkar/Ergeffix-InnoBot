
"""
Ergeffix Log Analyzer
--------------------
Reads simulated or ESP32-format CSV logs, calculates statistics,
flags unusual readings, and writes a JSON report.

Run from the project root:
    python backend/log_analyzer.py
"""

import csv
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "simulation"
ENV_FILE = DATA_DIR / "environment.csv"
ROBOT_FILE = DATA_DIR / "robot.csv"
REPORT_DIR = ROOT / "data" / "reports"
REPORT_FILE = REPORT_DIR / "analysis_report.json"


def read_csv(path):
    """Load CSV rows safely."""
    if not path.exists():
        print(f"[WARNING] File not found: {path}")
        return []

    try:
        with path.open("r", newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))
    except (OSError, csv.Error) as exc:
        print(f"[ERROR] Cannot read {path.name}: {exc}")
        return []


def number(row, key, default=None):
    """Convert a CSV field to a number."""
    try:
        value = row.get(key, "")
        if value is None or str(value).strip() == "":
            return default

        result = float(value)
        return result if math.isfinite(result) else default
    except (ValueError, TypeError):
        return default


def valid_values(rows, key, valid_flag=None):
    """Extract numeric values, optionally respecting a validity column."""
    values = []

    for row in rows:
        if valid_flag is not None:
            flag = str(row.get(valid_flag, "1")).strip().lower()
            if flag not in ("1", "true", "yes"):
                continue

        value = number(row, key)
        if value is not None:
            values.append(value)

    return values


def summarize(values, unit=""):
    """Calculate descriptive statistics."""
    if not values:
        return {
            "count": 0,
            "minimum": None,
            "maximum": None,
            "average": None,
            "median": None,
            "standard_deviation": None,
            "unit": unit,
        }

    return {
        "count": len(values),
        "minimum": round(min(values), 2),
        "maximum": round(max(values), 2),
        "average": round(statistics.mean(values), 2),
        "median": round(statistics.median(values), 2),
        "standard_deviation": round(
            statistics.pstdev(values), 2
        ),
        "unit": unit,
    }


def add_alert(alerts, severity, code, message, timestamp_ms=None):
    alerts.append({
        "severity": severity,
        "code": code,
        "message": message,
        "timestamp_ms": timestamp_ms,
    })


def analyze_environment(rows, alerts):
    temperatures = valid_values(
        rows, "temperature_c", "temperature_valid"
    )
    humidities = valid_values(
        rows, "humidity_percent", "humidity_valid"
    )
    light_values = valid_values(rows, "ldr_adc_percent")
    raw_light = valid_values(rows, "ldr_raw")

    # These are configurable demonstration thresholds, not medical,
    # fire-safety, or certified environmental limits.
    for row in rows:
        timestamp = number(row, "timestamp_ms")
        temp = number(row, "temperature_c")
        humidity = number(row, "humidity_percent")
        light = number(row, "ldr_adc_percent")

        temp_valid = str(
            row.get("temperature_valid", "1")
        ).strip().lower() in ("1", "true", "yes")

        humidity_valid = str(
            row.get("humidity_valid", "1")
        ).strip().lower() in ("1", "true", "yes")

        if temp_valid and temp is not None:
            if temp >= 35:
                add_alert(
                    alerts, "WARNING", "HIGH_TEMPERATURE",
                    f"Temperature reading is {temp:.1f} °C.",
                    timestamp,
                )
            elif temp < 5:
                add_alert(
                    alerts, "INFO", "LOW_TEMPERATURE",
                    f"Temperature reading is {temp:.1f} °C.",
                    timestamp,
                )

        if humidity_valid and humidity is not None:
            if humidity >= 80:
                add_alert(
                    alerts, "WARNING", "HIGH_HUMIDITY",
                    f"Humidity reading is {humidity:.1f}%.",
                    timestamp,
                )

        if light is not None and (light < 5 or light > 95):
            add_alert(
                alerts, "INFO", "LIGHT_NEAR_RANGE_LIMIT",
                f"LDR ADC percentage is {light:.1f}%. "
                "Check sensor placement and calibration if unexpected.",
                timestamp,
            )

    return {
        "temperature_c": summarize(temperatures, "°C"),
        "humidity_percent": summarize(humidities, "%"),
        "ldr_adc_percent": summarize(light_values, "% of ADC range"),
        "ldr_raw": summarize(raw_light, "ADC counts"),
        "rows_read": len(rows),
        "valid_temperature_samples": len(temperatures),
        "valid_humidity_samples": len(humidities),
    }


def analyze_robot(rows, alerts):
    distances = valid_values(rows, "distance_cm")
    left_values = valid_values(rows, "line_left")
    center_values = valid_values(rows, "line_center")
    right_values = valid_values(rows, "line_right")

    obstacle_counts = {}
    heartbeat_failures = 0
    motor_moving_rows = 0

    for row in rows:
        timestamp = number(row, "timestamp_ms")
        distance = number(row, "distance_cm")
        obstacle = row.get("obstacle_state", "UNKNOWN").strip()

        obstacle_counts[obstacle] = (
            obstacle_counts.get(obstacle, 0) + 1
        )

        if distance is not None and distance <= 15:
            add_alert(
                alerts, "WARNING", "OBSTACLE_VERY_CLOSE",
                f"Recorded obstacle distance: {distance:.1f} cm. "
                "This is a simulated threshold alert, not a live safety system.",
                timestamp,
            )
        elif distance is not None and distance <= 30:
            add_alert(
                alerts, "INFO", "OBSTACLE_CAUTION",
                f"Recorded obstacle distance: {distance:.1f} cm.",
                timestamp,
            )

        heartbeat = str(
            row.get("heartbeat_alive", "0")
        ).strip().lower()

        if heartbeat not in ("1", "true", "yes"):
            heartbeat_failures += 1
            add_alert(
                alerts, "WARNING", "HEARTBEAT_MISSING",
                "Robot telemetry row reports a missing heartbeat.",
                timestamp,
            )

        moving = str(
            row.get("motor_moving", "0")
        ).strip().lower()

        if moving in ("1", "true", "yes"):
            motor_moving_rows += 1

    return {
        "distance_cm": summarize(distances, "cm"),
        "line_left": summarize(left_values, "ADC counts"),
        "line_center": summarize(center_values, "ADC counts"),
        "line_right": summarize(right_values, "ADC counts"),
        "rows_read": len(rows),
        "obstacle_state_counts": obstacle_counts,
        "heartbeat_failure_rows": heartbeat_failures,
        "motor_moving_rows": motor_moving_rows,
    }


def build_recommendations(environment, robot, alerts):
    recommendations = []

    temp = environment["temperature_c"]
    humidity = environment["humidity_percent"]
    light = environment["ldr_adc_percent"]

    if temp["count"] == 0:
        recommendations.append(
            "No valid temperature samples. Check the CSV file and "
            "temperature_valid field."
        )

    if humidity["count"] == 0:
        recommendations.append(
            "No valid humidity samples. Check the CSV file and "
            "humidity_valid field."
        )

    if light["count"] > 0:
        recommendations.append(
            "LDR values represent a percentage of the ADC range, not lux. "
            "Calibrate against a known light reference before making "
            "lighting-efficiency decisions."
        )

    if robot["rows_read"] == 0:
        recommendations.append(
            "No robot telemetry rows were found. Check robot.csv."
        )

    if robot["heartbeat_failure_rows"] > 0:
        recommendations.append(
            "Review heartbeat failures and communication timeouts "
            "before enabling any motor operation."
        )

    if robot["motor_moving_rows"] > 0:
        recommendations.append(
            "Some rows report motor movement. Verify that this matches "
            "the intended test mode and safety configuration."
        )

    if not alerts:
        recommendations.append(
            "No configured thresholds were crossed in the analyzed rows. "
            "This does not prove the physical system is safe."
        )

    recommendations.append(
        "Correlations between light, temperature, and humidity do not "
        "by themselves establish energy efficiency or causation."
    )

    return recommendations


def main():
    print("\nERGEFFIX LOG ANALYZER")
    print("=" * 45)

    environment_rows = read_csv(ENV_FILE)
    robot_rows = read_csv(ROBOT_FILE)

    alerts = []

    environment = analyze_environment(
        environment_rows, alerts
    )
    robot = analyze_robot(robot_rows, alerts)

    recommendations = build_recommendations(
        environment, robot, alerts
    )

    report = {
        "project": "Ergeffix",
        "report_generated_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "data_source": "SIMULATED_OR_CSV_IMPORT",
        "simulation_notice": (
            "Values are only simulated if the input CSVs came from "
            "tests/simulate_robot.py. This report is not a hardware "
            "safety certification."
        ),
        "input_files": {
            "environment": str(ENV_FILE),
            "robot": str(ROBOT_FILE),
        },
        "environment": environment,
        "robot": robot,
        "alert_count": len(alerts),
        "alerts": alerts,
        "recommendations": recommendations,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"Environment rows: {len(environment_rows)}")
    print(f"Robot rows:       {len(robot_rows)}")
    print(f"Alerts generated: {len(alerts)}")
    print(f"\nReport saved to:\n{REPORT_FILE}")

    print("\nTEMPERATURE")
    print(json.dumps(environment["temperature_c"], indent=2))

    print("\nHUMIDITY")
    print(json.dumps(environment["humidity_percent"], indent=2))

    print("\nOBSTACLE DISTANCE")
    print(json.dumps(robot["distance_cm"], indent=2))

    print("\nRECOMMENDATIONS")
    for item in recommendations:
        print(f"- {item}")

    print("\nAnalysis complete!")


if __name__ == "__main__":
    main()
