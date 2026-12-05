from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from PIL import Image, ImageQt
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)


class MetricCard(QFrame):
    def __init__(self, title: str, accent: str = "#16a34a"):
        super().__init__()
        self.setObjectName("metricCard")
        self.setStyleSheet(
            f"#metricCard {{background:#ffffff;border:1px solid #dfe5ec;border-radius:12px;}}"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(5)

        title_label = QLabel(title.upper())
        title_label.setStyleSheet("color:#788397;font-size:10px;font-weight:700;letter-spacing:1px;")
        self.value_label = QLabel("—")
        self.value_label.setStyleSheet(f"color:{accent};font-size:26px;font-weight:800;")
        self.detail_label = QLabel("Waiting for data")
        self.detail_label.setStyleSheet("color:#667085;font-size:11px;")
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)

    def set_value(self, value: str, detail: str = "") -> None:
        self.value_label.setText(value)
        self.detail_label.setText(detail)


class SectionCard(QFrame):
    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        self.setStyleSheet("background:#ffffff;border:1px solid #dfe5ec;border-radius:12px;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        heading = QLabel(title)
        heading.setStyleSheet("color:#172033;font-size:15px;font-weight:800;")
        layout.addWidget(heading)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setStyleSheet("color:#7b8494;font-size:11px;")
            layout.addWidget(sub)
        self.body = QVBoxLayout()
        layout.addLayout(self.body)


class CameraPreview(QLabel):
    def __init__(self):
        super().__init__("Waiting for camera capture")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(260)
        self.setStyleSheet("background:#111827;color:#9ca3af;border-radius:10px;")

    def set_image_path(self, path: Optional[Path]) -> None:
        if not path or not path.is_file():
            self.setText("Waiting for camera capture")
            self.setPixmap(QPixmap())
            return
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.setText("Captured file could not be decoded")
            return
        self.setPixmap(pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)


class TrendPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background:#ffffff;border:1px solid #dfe5ec;border-radius:12px;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        heading = QLabel("Live Sensor Trends")
        heading.setStyleSheet("color:#172033;font-size:15px;font-weight:800;")
        layout.addWidget(heading)
        self.chart = QLabel("No trend data")
        self.chart.setAlignment(Qt.AlignCenter)
        self.chart.setMinimumHeight(180)
        self.chart.setStyleSheet("background:#f8fafc;color:#7b8494;border-radius:8px;")
        layout.addWidget(self.chart)

    def set_text(self, text: str) -> None:
        self.chart.setText(text)


class ErgeffixMainWindow(QMainWindow):
    def __init__(self, project_root: Path):
        super().__init__()
        self.project_root = project_root
        self.database_path = project_root / "data" / "ergeffix.db"
        self.backend_url = "http://127.0.0.1:8780"
        self.ollama_url = "http://127.0.0.1:11434"

        self.setWindowTitle("Ergeffix Environmental Data Analysis Console")
        self.resize(1280, 820)
        self.setMinimumSize(1024, 700)

        self._build_ui()
        self._apply_theme()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(3000)
        self.refresh_data()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(210)
        sidebar.setObjectName("sidebar")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(18, 20, 18, 16)
        side_layout.setSpacing(8)

        brand = QLabel("ERG EFFIX")
        brand.setStyleSheet("font-size:20px;font-weight:900;color:#172033;")
        subtitle = QLabel("Environmental Intelligence")
        subtitle.setStyleSheet("font-size:10px;color:#798497;")
        side_layout.addWidget(brand)
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(18)

        nav_items = ["Overview", "Live Cameras", "Zones", "AI Analysis", "Reports", "Settings"]
        self.nav_list = QListWidget()
        self.nav_list.setObjectName("nav")
        for index, item in enumerate(nav_items):
            entry = QListWidgetItem(item)
            self.nav_list.addItem(entry)
        self.nav_list.setCurrentRow(0)
        side_layout.addWidget(self.nav_list)
        side_layout.addStretch()

        self.ai_status = QLabel("●  AI offline")
        self.ai_status.setStyleSheet("color:#d97706;font-size:11px;padding:8px;")
        side_layout.addWidget(self.ai_status)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 18, 24, 18)
        content_layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("System Overview")
        title.setStyleSheet("font-size:22px;font-weight:800;color:#172033;")
        header.addWidget(title)
        header.addStretch()
        self.last_update = QLabel("Last update: —")
        self.last_update.setStyleSheet("color:#7b8494;font-size:11px;")
        header.addWidget(self.last_update)
        content_layout.addLayout(header)

        metrics = QHBoxLayout()
        self.temperature_card = MetricCard("Temperature", "#ef6c32")
        self.humidity_card = MetricCard("Humidity", "#2879bd")
        self.lighting_card = MetricCard("Lighting", "#e6a700")
        self.zone_card = MetricCard("Active Zone", "#16a34a")
        for card in (self.temperature_card, self.humidity_card, self.lighting_card, self.zone_card):
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            metrics.addWidget(card)
        content_layout.addLayout(metrics)

        split = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        camera_card = SectionCard("Live Camera", "Latest uploaded room capture")
        self.camera_preview = CameraPreview()
        camera_card.body.addWidget(self.camera_preview)
        left_layout.addWidget(camera_card)

        self.trend_panel = TrendPanel()
        left_layout.addWidget(self.trend_panel)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        analysis_card = SectionCard("AI Insights", "Text and vision analysis results")
        self.analysis_text = QLabel(
            "Ollama and vision models are not connected. Sensor data and camera captures are available for analysis."
        )
        self.analysis_text.setWordWrap(True)
        self.analysis_text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.analysis_text.setMinimumHeight(180)
        self.analysis_text.setStyleSheet("color:#4b5563;font-size:12px;line-height:1.5;")
        analysis_card.body.addWidget(self.analysis_text)

        self.analysis_input = QLineEdit()
        self.analysis_input.setPlaceholderText("Ask Ergeffix about the current zone…")
        self.analysis_input.returnPressed.connect(self.ask_ai)
        analysis_card.body.addWidget(self.analysis_input)
        right_layout.addWidget(analysis_card)

        alerts_card = SectionCard("Alerts & Recommendations", "Current evidence-based system state")
        self.alerts_list = QListWidget()
        self.alerts_list.setObjectName("alerts")
        alerts_card.body.addWidget(self.alerts_list)
        right_layout.addWidget(alerts_card)

        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([760, 420])
        content_layout.addWidget(split, 1)

        root.addWidget(sidebar)
        root.addWidget(content, 1)

        status = QStatusBar()
        self.setStatusBar(status)
        status.showMessage("Backend: checking…  |  Ollama: offline")

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background:#f4f6f9; color:#172033; font-family:'Segoe UI','Ubuntu'; }
            #sidebar { background:#edf1f5; border-right:1px solid #dfe5ec; }
            QListWidget#nav { border:none; background:transparent; }
            QListWidget#nav::item { padding:11px 12px; border-radius:7px; color:#687386; }
            QListWidget#nav::item:selected { background:#ffffff; color:#172033; font-weight:700; }
            QLineEdit { background:#f8fafc;border:1px solid #dfe5ec;border-radius:8px;padding:9px;color:#172033; }
            QListWidget#alerts { border:none; background:transparent; }
            QListWidget#alerts::item { padding:8px 4px;border-bottom:1px solid #eef1f5;color:#4b5563; }
        """)

    def database_rows(self, query: str, parameters=()) -> list:
        if not self.database_path.is_file():
            return []
        try:
            with sqlite3.connect(self.database_path) as connection:
                connection.row_factory = sqlite3.Row
                return [dict(row) for row in connection.execute(query, parameters).fetchall()]
        except sqlite3.Error:
            return []

    def refresh_data(self) -> None:
        sensor_rows = self.database_rows(
            "SELECT * FROM sensor_readings ORDER BY timestamp_ms DESC LIMIT 1"
        )
        capture_rows = self.database_rows(
            "SELECT * FROM camera_captures ORDER BY timestamp_ms DESC LIMIT 1"
        )

        if sensor_rows:
            sensor = sensor_rows[0]
            temperature = sensor.get("temperature_c")
            humidity = sensor.get("humidity_percent")
            lux = sensor.get("lux")
            zone = sensor.get("zone") or "Unspecified"

            self.temperature_card.set_value(
                f"{temperature:.1f} °C" if temperature is not None else "—",
                "Measured sensor reading",
            )
            self.humidity_card.set_value(
                f"{humidity:.1f} %RH" if humidity is not None else "—",
                "Relative humidity",
            )
            self.lighting_card.set_value(
                f"{lux:.0f} lux" if lux is not None else "—",
                "Estimated/recorded value",
            )
            self.zone_card.set_value(str(zone).replace("_", " ").title(), "Latest zone reading")

            trend_rows = self.database_rows(
                "SELECT timestamp_ms, temperature_c, humidity_percent, lux FROM sensor_readings WHERE zone=? ORDER BY timestamp_ms DESC LIMIT 12",
                (sensor.get("zone") or "",),
            )
            if trend_rows:
                trend_rows.reverse()
                temp_values = [r.get("temperature_c") for r in trend_rows if r.get("temperature_c") is not None]
                humidity_values = [r.get("humidity_percent") for r in trend_rows if r.get("humidity_percent") is not None]
                lux_values = [r.get("lux") for r in trend_rows if r.get("lux") is not None]
                self.trend_panel.set_text(
                    f"Temperature: {temp_values[-1]:.1f} °C  ·  Humidity: {humidity_values[-1]:.1f} %RH  ·  Lux: {lux_values[-1]:.0f}\n"
                    f"{len(trend_rows)} recent samples"
                )

            alerts = []
            if temperature is not None:
                if temperature < 20:
                    alerts.append("Temperature is below the configured comfort band.")
                elif temperature > 26:
                    alerts.append("Temperature is above the configured comfort band.")
            if humidity is not None and humidity > 70:
                alerts.append("Elevated relative humidity; review dampness risk.")
            if not alerts:
                alerts.append("No obvious comfort anomaly in the latest reading.")
            self.alerts_list.clear()
            for alert in alerts:
                QListWidgetItem(alert, self.alerts_list)
        else:
            self.temperature_card.set_value("—", "No sensor data")
            self.humidity_card.set_value("—", "No sensor data")
            self.lighting_card.set_value("—", "No sensor data")
            self.zone_card.set_value("—", "No sensor data")

        if capture_rows:
            capture = capture_rows[0]
            image_path = self.project_root / capture["image_path"]
            self.camera_preview.set_image_path(image_path)

        ollama_running = False
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=1)
            ollama_running = response.status_code == 200
        except requests.RequestException:
            pass

        if ollama_running:
            self.ai_status.setText("●  AI online")
            self.ai_status.setStyleSheet("color:#16a34a;font-size:11px;padding:8px;")
        else:
            self.ai_status.setText("●  AI offline")
            self.ai_status.setStyleSheet("color:#d97706;font-size:11px;padding:8px;")

        self.last_update.setText(f"Last update: {datetime.now().strftime('%H:%M:%S')}")
        self.statusBar().showMessage(
            f"Database: {'connected' if self.database_path.is_file() else 'missing'}  |  Ollama: {'online' if ollama_running else 'offline'}"
        )

    def ask_ai(self) -> None:
        question = self.analysis_input.text().strip()
        if not question:
            return
        self.analysis_text.setText(
            "AI model integration is prepared but Ollama and its Qwen/LLaVA models are not available yet.\n\n"
            f"Queued question: {question}"
        )
        self.analysis_input.clear()
