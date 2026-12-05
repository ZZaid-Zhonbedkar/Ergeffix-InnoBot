"""Ergeffix MCP database server.

Exposes the Rust backend SQLite database and captured image files to MCP clients.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "data" / "ergeffix.db"

mcp = FastMCP("Ergeffix Database")


def connect() -> sqlite3.Connection:
    if not DATABASE_PATH.exists():
        raise RuntimeError(f"Database not found: {DATABASE_PATH}")
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def rows_as_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


@mcp.tool()
def database_summary() -> dict[str, Any]:
    """Return database health and row counts for captures, sensors, and analyses."""
    with connect() as connection:
        counts = {}
        for table in ("camera_captures", "sensor_readings", "analysis_results"):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            counts[table] = count
        latest_capture = connection.execute(
            "SELECT timestamp_ms, camera_id, area, category, lighting, image_path "
            "FROM camera_captures ORDER BY timestamp_ms DESC LIMIT 1"
        ).fetchone()
        latest_sensor = connection.execute(
            "SELECT timestamp_ms, source_device, zone, temperature_c, humidity_percent, lux "
            "FROM sensor_readings ORDER BY timestamp_ms DESC LIMIT 1"
        ).fetchone()
    return {
        "database": str(DATABASE_PATH),
        "counts": counts,
        "latest_capture": dict(latest_capture) if latest_capture else None,
        "latest_sensor": dict(latest_sensor) if latest_sensor else None,
    }


@mcp.tool()
def list_camera_captures(camera_id: str | None = None, limit: int = 100) -> dict[str, Any]:
    """List recent captured images and metadata, optionally for one camera."""
    limit = max(1, min(limit, 1000))
    with connect() as connection:
        if camera_id:
            rows = connection.execute(
                "SELECT id, timestamp_ms, camera_id, area, category, lighting, image_path, bytes "
                "FROM camera_captures WHERE camera_id = ? ORDER BY timestamp_ms DESC LIMIT ?",
                (camera_id, limit),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT id, timestamp_ms, camera_id, area, category, lighting, image_path, bytes "
                "FROM camera_captures ORDER BY timestamp_ms DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return {"count": len(rows), "captures": rows_as_dicts(rows)}


@mcp.tool()
def list_sensor_readings(zone: str | None = None, limit: int = 1000) -> dict[str, Any]:
    """List recent sensor readings, optionally filtered by room/zone."""
    limit = max(1, min(limit, 10000))
    with connect() as connection:
        if zone:
            rows = connection.execute(
                "SELECT id, timestamp_ms, source_device, zone, temperature_c, humidity_percent, "
                "lux, distance_cm, ldr_adc, raw_json, quality FROM sensor_readings "
                "WHERE zone = ? ORDER BY timestamp_ms DESC LIMIT ?",
                (zone, limit),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT id, timestamp_ms, source_device, zone, temperature_c, humidity_percent, "
                "lux, distance_cm, ldr_adc, raw_json, quality FROM sensor_readings "
                "ORDER BY timestamp_ms DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return {"count": len(rows), "readings": rows_as_dicts(rows)}


@mcp.tool()
def get_latest_zone_state(zone: str) -> dict[str, Any]:
    """Get the latest sensor reading and latest image metadata for a zone."""
    with connect() as connection:
        sensor = connection.execute(
            "SELECT * FROM sensor_readings WHERE zone = ? ORDER BY timestamp_ms DESC LIMIT 1",
            (zone,),
        ).fetchone()
        capture = connection.execute(
            "SELECT * FROM camera_captures WHERE area = ? ORDER BY timestamp_ms DESC LIMIT 1",
            (zone,),
        ).fetchone()
    return {
        "zone": zone,
        "sensor": dict(sensor) if sensor else None,
        "capture": dict(capture) if capture else None,
    }


@mcp.tool()
def get_capture_image(capture_id: int) -> dict[str, Any]:
    """Resolve a database capture ID to its local image path and metadata."""
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM camera_captures WHERE id = ?",
            (capture_id,),
        ).fetchone()
    if not row:
        return {"found": False, "capture_id": capture_id}

    result = dict(row)
    absolute_path = PROJECT_ROOT / result["image_path"]
    result["absolute_image_path"] = str(absolute_path)
    result["image_exists"] = absolute_path.is_file()
    result["found"] = True
    return result


@mcp.tool()
def export_sensor_csv(zone: str | None = None, limit: int = 10000) -> dict[str, str | int]:
    """Export recent sensor readings as CSV text for notebook ingestion."""
    payload = list_sensor_readings(zone=zone, limit=limit)
    readings = payload["readings"]
    output = io.StringIO()
    if readings:
        writer = csv.DictWriter(output, fieldnames=list(readings[0].keys()))
        writer.writeheader()
        writer.writerows(readings)
    return {"rows": len(readings), "csv": output.getvalue()}


if __name__ == "__main__":
    mcp.run(transport="stdio")
