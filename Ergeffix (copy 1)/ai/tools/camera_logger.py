
"""Local HTTP receiver for Ergeffix ESP32-CAM JPEG images.

The receiver stores images on the computer and appends metadata to CSV.
It never controls robot motors.
"""

import csv
import os
import secrets
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CAMERA_DIR = PROJECT_ROOT / "data" / "camera"
IMAGE_DIR = CAMERA_DIR / "images"
LOG_FILE = CAMERA_DIR / "camera_log.csv"

HOST = os.getenv("ERGEFFIX_CAMERA_HOST", "127.0.0.1")
PORT = int(os.getenv("ERGEFFIX_CAMERA_PORT", "8766"))
UPLOAD_TOKEN = os.getenv(
    "ERGEFFIX_CAMERA_TOKEN",
    "dev-only-change-me",
)

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MiB
CSV_FIELDS = [
    "timestamp_utc",
    "filename",
    "source",
    "content_type",
    "size_bytes",
    "notes",
]

LOG_LOCK = threading.Lock()


def prepare_storage():
    """Create storage folders and the CSV header if necessary."""
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    CAMERA_DIR.mkdir(parents=True, exist_ok=True)

    if not LOG_FILE.exists():
        with LOG_LOCK:
            if not LOG_FILE.exists():
                with LOG_FILE.open(
                    "w", newline="", encoding="utf-8"
                ) as file:
                    writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
                    writer.writeheader()


def record_image(filename, source, content_type, size, notes=""):
    """Append one image record to the CSV log."""
    prepare_storage()

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "filename": filename,
        "source": source,
        "content_type": content_type,
        "size_bytes": size,
        "notes": notes,
    }

    with LOG_LOCK:
        with LOG_FILE.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writerow(record)

    return record


class CameraRequestHandler(BaseHTTPRequestHandler):
    server_version = "ErgeffixCameraReceiver/1.0"

    def send_json(self, status, payload):
        import json

        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/camera/status":
            self.send_json(200, {
                "service": "Ergeffix Camera Receiver",
                "status": "ready",
                "storage": str(IMAGE_DIR),
                "max_image_bytes": MAX_IMAGE_BYTES,
            })
            return

        self.send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        path = urlparse(self.path).path

        if path != "/api/camera/upload":
            self.send_json(404, {"error": "Endpoint not found"})
            return

        supplied_token = self.headers.get("X-Ergeffix-Token", "")
        if not secrets.compare_digest(supplied_token, UPLOAD_TOKEN):
            self.send_json(401, {"error": "Invalid upload token"})
            return

        content_type = self.headers.get("Content-Type", "")
        if content_type.split(";")[0].strip().lower() != "image/jpeg":
            self.send_json(415, {"error": "Content-Type must be image/jpeg"})
            return

        length_header = self.headers.get("Content-Length", "")
        try:
            size = int(length_header)
        except (ValueError, TypeError):
            self.send_json(411, {"error": "Valid Content-Length required"})
            return

        if size <= 0 or size > MAX_IMAGE_BYTES:
            self.send_json(413, {
                "error": f"Image must be between 1 and {MAX_IMAGE_BYTES} bytes"
            })
            return

        image_bytes = self.rfile.read(size)

        if len(image_bytes) != size:
            self.send_json(400, {"error": "Incomplete upload"})
            return

        # Basic JPEG signature check. This is not a full image decoder.
        if not (
            image_bytes.startswith(b"\xff\xd8")
            and image_bytes.endswith(b"\xff\xd9")
        ):
            self.send_json(400, {"error": "Invalid JPEG signature"})
            return

        timestamp = datetime.now(timezone.utc)
        filename = "capture_" + timestamp.strftime(
            "%Y%m%dT%H%M%S_%fZ"
        ) + ".jpg"

        destination = IMAGE_DIR / filename
        temporary = destination.with_suffix(".jpg.tmp")

        try:
            temporary.write_bytes(image_bytes)
            temporary.replace(destination)

            source = self.headers.get("X-Ergeffix-Source", "ESP32-CAM")
            if source not in ("ESP32-CAM", "SIMULATED"):
                source = "UNKNOWN"

            record = record_image(
                filename=filename,
                source=source,
                content_type="image/jpeg",
                size=len(image_bytes),
                notes="JPEG signature checked; full image decoding not performed",
            )

        except OSError as exc:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

            self.send_json(500, {"error": f"Could not save image: {exc}"})
            return

        self.send_json(201, {
            "message": "Image saved",
            "record": record,
            "image_path": str(destination),
        })

    def log_message(self, format_string, *args):
        # Keep HTTP access logs concise.
        print("[CameraReceiver]", format_string % args)


def main():
    prepare_storage()

    server = ThreadingHTTPServer((HOST, PORT), CameraRequestHandler)

    print("=" * 60)
    print("ERGEFFIX CAMERA RECEIVER")
    print("=" * 60)
    print(f"Listening on: http://{HOST}:{PORT}")
    print(f"Image folder: {IMAGE_DIR}")
    print(f"CSV log:      {LOG_FILE}")
    print(f"Max upload:   {MAX_IMAGE_BYTES} bytes")
    print("Upload endpoint: POST /api/camera/upload")
    print("Status endpoint: GET  /api/camera/status")

    if UPLOAD_TOKEN == "dev-only-change-me":
        print("WARNING: Using the development token.")
        print("Set ERGEFFIX_CAMERA_TOKEN before accepting network uploads.")

    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping camera receiver...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
