from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QBarSet, QBarSeries, QBarCategoryAxis, QValueAxis
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QPushButton, QSizePolicy, QStackedWidget, QStatusBar,
    QVBoxLayout, QWidget, QGridLayout, QScrollArea,
)


COLORS = {
    "orange": "#d99042", "blue": "#6d86ad", "green": "#87a65a",
    "red": "#bd6a63", "ink": "#26344a", "muted": "#7b8494",
    "panel": "#f1f3f5", "card": "#fafafa", "sidebar": "#30486a",
}


class ZoneCard(QFrame):
    def __init__(self, name: str, efficiency: Optional[int] = None, accent: str = "#d99042"):
        super().__init__()
        self.setStyleSheet("background:#fafafa;border:1px solid #dde2e7;border-radius:14px;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(4)
        title = QLabel(name.upper())
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color:#26344a;font-size:13px;font-weight:800;border:none;")
        efficiency_text = f" — {efficiency}% efficiency" if efficiency is not None else ""
        meta = QLabel(f"🌡 —  ·  💧 —{efficiency_text}")
        meta.setAlignment(Qt.AlignCenter)
        meta.setStyleSheet("color:#69758a;font-size:11px;border:none;")
        layout.addWidget(title)
        layout.addWidget(meta)
        self.meta = meta

    def set_values(self, efficiency: Optional[int], temperature: Optional[float], humidity: Optional[float]):
        temp = "—" if temperature is None else f"{temperature:.0f}°C"
        rh = "—" if humidity is None else f"{humidity:.0f}% RH"
        eff = "—" if efficiency is None else f"{efficiency}% efficiency"
        self.meta.setText(f"🌡 {temp}  ·  💧 {rh}  ·  {eff}")


class Card(QFrame):
    def __init__(self, title: str = ""):
        super().__init__()
        self.setStyleSheet("background:#fafafa;border:1px solid #dde2e7;border-radius:14px;")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 14, 16, 14)
        self.layout.setSpacing(8)
        if title:
            heading = QLabel(title)
            heading.setStyleSheet("color:#26344a;font-size:14px;font-weight:800;border:none;")
            self.layout.addWidget(heading)


class GaugeWidget(QWidget):
    def __init__(self, title: str = "Aggregate Efficiency"):
        super().__init__()
        self.title = title
        self.value = 0
        self.setMinimumHeight(190)

    def set_value(self, value: int) -> None:
        self.value = max(0, min(100, value))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#fafafa"))
        painter.setPen(QColor("#26344a"))
        painter.setFont(self.font())
        painter.drawText(20, 24, self.title)

        rect = self.rect().adjusted(24, 34, -24, -24)
        start_angle = 225 * 16
        span_angle = -270 * 16
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#dfe4e8"))
        painter.drawArc(rect, start_angle, span_angle)
        painter.setBrush(QColor("#d99042"))
        painter.drawArc(rect, start_angle, int(span_angle * self.value / 100))

        painter.setPen(QColor("#26344a"))
        font = painter.font()
        font.setPointSize(19)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignCenter, f"{self.value}%")
        painter.end()


class LineChart(QChartView):
    def __init__(self, title: str):
        super().__init__()
        self.chart = QChart()
        self.chart.setTitle(title)
        self.chart.setBackgroundVisible(False)
        self.chart.setTitleBrush(QColor("#26344a"))
        self.chart.legend().setVisible(True)
        self.chart.legend().setLabelColor(QColor("#69758a"))
        self.setChart(self.chart)
        self.setRenderHint(QPainter.Antialiasing)

    def set_series(self, values: dict[str, list[float]], y_title: str = "Value"):
        self.chart.removeAllSeries()
        colors = ["#d99042", "#6d86ad", "#87a65a", "#bd6a63", "#8a7da4"]
        axis_x = QValueAxis()
        axis_x.setLabelFormat("%d")
        axis_x.setTitleText("Sample")
        axis_x.setGridLineColor(QColor("#e5e8ec"))
        axis_y = QValueAxis()
        axis_y.setLabelFormat("%.1f")
        axis_y.setTitleText(y_title)
        axis_y.setGridLineColor(QColor("#e5e8ec"))
        self.chart.removeAxis(self.chart.axes()[0]) if self.chart.axes() else None
        self.chart.addAxis(axis_x, Qt.AlignBottom)
        self.chart.addAxis(axis_y, Qt.AlignLeft)
        all_values: list[float] = []
        for index, (name, series_values) in enumerate(values.items()):
            series = QLineSeries()
            series.setName(name)
            series.setColor(QColor(colors[index % len(colors)]))
            for x, y in enumerate(series_values):
                if y is not None:
                    series.append(x, y)
            all_values.extend(y for y in series_values if y is not None)
            self.chart.addSeries(series)
            series.attachAxis(axis_x)
            series.attachAxis(axis_y)
        if all_values:
            axis_y.setRange(min(all_values) - 2, max(all_values) + 2)


class BarChart(QChartView):
    def __init__(self, title: str):
        super().__init__()
        self.chart = QChart()
        self.chart.setTitle(title)
        self.chart.setBackgroundVisible(False)
        self.chart.setTitleBrush(QColor("#26344a"))
        self.setChart(self.chart)
        self.setRenderHint(QPainter.Antialiasing)

    def set_values(self, labels: list[str], values: list[float], colors: list[str]):
        self.chart.removeAllSeries()
        series = QBarSeries()
        barset = QBarSet("Wasted energy")
        for value, color in zip(values, colors):
            barset.append(value)
        series.append(barset)
        self.chart.addSeries(series)
        axis_x = QBarCategoryAxis()
        axis_x.append(labels)
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setLabelFormat("%.0f")
        self.chart.addAxis(axis_x, Qt.AlignBottom)
        self.chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_x)
        series.attachAxis(axis_y)


class CameraPreview(QLabel):
    def __init__(self):
        super().__init__("Waiting for camera capture")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(270)
        self.setStyleSheet("background:#20293a;color:#9ca3af;border-radius:10px;")
        self._path: Optional[Path] = None

    def set_image_path(self, path: Optional[Path]):
        self._path = path
        if not path or not path.is_file():
            self.setPixmap(QPixmap())
            self.setText("Waiting for camera capture")
            return
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.setPixmap(QPixmap())
            self.setText("Captured file could not be decoded")
            return
        self.setPixmap(pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._path:
            pixmap = QPixmap(str(self._path))
            if not pixmap.isNull():
                self.setPixmap(pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


class ErgeffixElegantWindow(QMainWindow):
    def __init__(self, project_root: Path):
        super().__init__()
        self.project_root = project_root
        self.database_path = project_root / "data" / "ergeffix.db"
        self.ollama_url = "http://127.0.0.1:11434"
        self.setWindowTitle("Ergeffix — Environmental Intelligence")
        self.resize(1440, 900)
        self.setMinimumSize(1180, 760)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("background:#30486a;border:none;")
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 24, 20, 18)
        side.setSpacing(8)

        brand = QLabel("ERG EFFIX")
        brand.setStyleSheet("color:white;font-size:20px;font-weight:900;border:none;")
        subtitle = QLabel("Environmental Intelligence")
        subtitle.setStyleSheet("color:#b9c5d8;font-size:10px;border:none;")
        side.addWidget(brand)
        side.addWidget(subtitle)
        side.addSpacing(18)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        for name in ["Overview", "Live Cameras", "Zones", "AI Analysis", "Charts", "Reports", "Settings", "Documentation"]:
            item = QListWidgetItem(name)
            item.setForeground(Qt.white)
            self.nav.addItem(item)
        self.nav.setCurrentRow(0)
        self.nav.currentRowChanged.connect(self.show_page)
        side.addWidget(self.nav)
        side.addStretch()

        self.ai_status = QLabel("●  AI offline")
        self.ai_status.setStyleSheet("color:#f2c58d;font-size:11px;padding:8px;border:none;")
        side.addWidget(self.ai_status)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._overview_page())
        self.pages.addWidget(self._cameras_page())
        self.pages.addWidget(self._zones_page())
        self.pages.addWidget(self._ai_page())
        self.pages.addWidget(self._charts_page())
        self.pages.addWidget(self._reports_page())
        self.pages.addWidget(self._settings_page())
        self.pages.addWidget(self._documentation_page())

        root.addWidget(sidebar)
        root.addWidget(self.pages, 1)

        status = QStatusBar()
        self.setStatusBar(status)

        self._apply_theme()
        timer = QTimer(self)
        timer.timeout.connect(self.refresh_data)
        timer.start(3000)
        self.refresh_data()

    def _page_header(self, title: str, subtitle: str) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        heading = QLabel(title)
        heading.setStyleSheet("color:#26344a;font-size:24px;font-weight:850;border:none;")
        sub = QLabel(subtitle)
        sub.setStyleSheet("color:#7b8494;font-size:11px;border:none;")
        layout.addWidget(heading)
        layout.addWidget(sub)
        return container

    def _overview_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        layout.addWidget(self._page_header("System Overview", "Live environmental conditions and operational status"))

        metrics = QGridLayout()
        metrics.setSpacing(12)
        self.temperature_card = ZoneCard("Temperature")
        self.humidity_card = ZoneCard("Humidity")
        self.light_card = ZoneCard("Lighting")
        self.zone_card = ZoneCard("Active Zone")
        for col, card in enumerate([self.temperature_card, self.humidity_card, self.light_card, self.zone_card]):
            metrics.addWidget(card, 0, col)
        layout.addLayout(metrics)

        middle = QHBoxLayout()
        camera_card = Card("Live Camera")
        self.camera_preview = CameraPreview()
        camera_card.layout.addWidget(self.camera_preview)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        self.gauge = GaugeWidget()
        gauge_card = Card("Efficiency Summary")
        gauge_card.layout.addWidget(self.gauge)
        right_layout.addWidget(gauge_card)

        alerts_card = Card("Current Alerts")
        self.alerts = QListWidget()
        self.alerts.setStyleSheet("border:none;background:transparent;")
        alerts_card.layout.addWidget(self.alerts)
        right_layout.addWidget(alerts_card)

        middle.addWidget(camera_card, 3)
        middle.addWidget(right, 2)
        layout.addLayout(middle)

        trends = QHBoxLayout()
        self.temperature_chart = LineChart("Temperature Trend")
        self.humidity_chart = LineChart("Humidity Trend")
        trends.addWidget(self.temperature_chart)
        trends.addWidget(self.humidity_chart)
        layout.addLayout(trends)
        scroll.setWidget(page)
        return scroll

    def _cameras_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Live Cameras", "Latest ESP32-CAM capture and camera operations"))
        grid = QGridLayout()
        self.large_camera = CameraPreview()
        grid.addWidget(self.large_camera, 0, 0, 1, 2)
        card = Card("Capture Controls")
        info = QLabel("Camera ID: esp32-cam-room-1\nCategory: Automatic\nLighting: Unspecified")
        info.setStyleSheet("color:#69758a;border:none;")
        card.layout.addWidget(info)
        capture_button = QPushButton("Request Capture")
        capture_button.setObjectName("primary")
        card.layout.addWidget(capture_button)
        grid.addWidget(card, 1, 0)
        data_card = Card("Capture Metadata")
        self.capture_metadata = QLabel("No capture available")
        self.capture_metadata.setWordWrap(True)
        self.capture_metadata.setStyleSheet("color:#69758a;border:none;")
        data_card.layout.addWidget(self.capture_metadata)
        grid.addWidget(data_card, 1, 1)
        layout.addLayout(grid)
        layout.addStretch()
        return page

    def _zones_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Zone Monitor", "Room-by-room sensor and camera state"))
        self.zone_grid = QGridLayout()
        self.zone_grid.setSpacing(12)
        layout.addLayout(self.zone_grid)
        layout.addStretch()
        return page

    def _ai_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("AI Analysis", "Qwen text analysis and LLaVA image analysis"))
        top = QHBoxLayout()
        text_card = Card("Text Analysis — Qwen")
        self.qwen_output = QLabel("Ollama is offline. Qwen analysis will appear here after local model installation.")
        self.qwen_output.setWordWrap(True)
        self.qwen_output.setStyleSheet("color:#69758a;border:none;")
        text_card.layout.addWidget(self.qwen_output)
        vision_card = Card("Vision Analysis — LLaVA")
        self.llava_output = QLabel("No vision result. Upload or capture an image to prepare LLaVA evidence.")
        self.llava_output.setWordWrap(True)
        self.llava_output.setStyleSheet("color:#69758a;border:none;")
        vision_card.layout.addWidget(self.llava_output)
        top.addWidget(text_card)
        top.addWidget(vision_card)
        layout.addLayout(top)

        chat_card = Card("Ergeffix AI Assistant")
        self.chat_history = QListWidget()
        self.chat_history.setStyleSheet("border:none;background:transparent;")
        chat_card.layout.addWidget(self.chat_history)
        input_row = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Ask about comfort, humidity, lighting, efficiency or safety…")
        send = QPushButton("Send")
        send.setObjectName("primary")
        send.clicked.connect(self.send_chat)
        input_row.addWidget(self.chat_input)
        input_row.addWidget(send)
        chat_card.layout.addLayout(input_row)
        layout.addWidget(chat_card)
        return page

    def _charts_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Charts", "Engineering trends and efficiency indicators"))
        grid = QGridLayout()
        self.full_temperature_chart = LineChart("Temperature Over Time")
        self.full_humidity_chart = LineChart("Humidity Over Time")
        self.full_lux_chart = LineChart("Lighting Over Time")
        self.waste_chart = BarChart("Estimated Active-Load Waste")
        grid.addWidget(self.full_temperature_chart, 0, 0)
        grid.addWidget(self.full_humidity_chart, 0, 1)
        grid.addWidget(self.full_lux_chart, 1, 0)
        grid.addWidget(self.waste_chart, 1, 1)
        layout.addLayout(grid)
        return page

    def _reports_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Reports", "Generated AI, sensor and capture reports"))
        card = Card("Available Reports")
        self.reports_list = QListWidget()
        card.layout.addWidget(self.reports_list)
        layout.addWidget(card)
        return page

    def _settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Settings", "Local service and dashboard configuration"))
        card = Card("Connections")
        card.layout.addWidget(QLabel("Backend: http://127.0.0.1:8780"))
        card.layout.addWidget(QLabel("Ollama: http://127.0.0.1:11434"))
        card.layout.addWidget(QLabel("Database: data/ergeffix.db"))
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _documentation_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(self._page_header("Documentation", "Ergeffix architecture, safety and AI workflows"))
        card = Card("Local Documentation")
        doc_list = QListWidget()
        for doc in ["README.md", "docs/HARDWARE_PIN_MAP.md", "docs/ESP32_CAM_WIRING_AND_OTA.md", "python/mcp_server/README.md"]:
            doc_list.addItem(doc)
        card.layout.addWidget(doc_list)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def show_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)

    def database_rows(self, query: str, parameters=()) -> list[dict]:
        if not self.database_path.is_file():
            return []
        try:
            with sqlite3.connect(self.database_path) as connection:
                connection.row_factory = sqlite3.Row
                return [dict(row) for row in connection.execute(query, parameters).fetchall()]
        except sqlite3.Error:
            return []

    def refresh_data(self) -> None:
        sensors = self.database_rows("SELECT * FROM sensor_readings ORDER BY timestamp_ms DESC LIMIT 30")
        captures = self.database_rows("SELECT * FROM camera_captures ORDER BY timestamp_ms DESC LIMIT 20")

        if sensors:
            latest = sensors[0]
            temp = latest.get("temperature_c")
            humidity = latest.get("humidity_percent")
            lux = latest.get("lux")
            zone = latest.get("zone") or "Unspecified"

            self.temperature_card.meta.setText(f"🌡 {temp:.1f} °C" if temp is not None else "🌡 —")
            self.humidity_card.meta.setText(f"💧 {humidity:.1f} %RH" if humidity is not None else "💧 —")
            self.light_card.meta.setText(f"☀ {lux:.0f} lux" if lux is not None else "☀ —")
            self.zone_card.meta.setText(str(zone).replace("_", " ").title())

            efficiency = 100
            if temp is not None:
                efficiency -= max(0, abs(temp - 23) * 3)
            if humidity is not None:
                efficiency -= max(0, abs(humidity - 45))
            efficiency = max(0, min(100, round(efficiency)))
            self.gauge.set_value(efficiency)

            chronological = list(reversed(sensors))
            temps = [row.get("temperature_c") for row in chronological]
            humidities = [row.get("humidity_percent") for row in chronological]
            lux_values = [row.get("lux") for row in chronological]
            self.temperature_chart.set_series({"Temperature": temps}, "°C")
            self.humidity_chart.set_series({"Humidity": humidities}, "%RH")
            self.full_temperature_chart.set_series({"Temperature": temps}, "°C")
            self.full_humidity_chart.set_series({"Humidity": humidities}, "%RH")
            self.full_lux_chart.set_series({"Lighting": lux_values}, "lux")

            alerts: list[str] = []
            if temp is not None and temp < 20:
                alerts.append("Temperature below comfort target")
            if temp is not None and temp > 26:
                alerts.append("Temperature above comfort target")
            if humidity is not None and humidity > 70:
                alerts.append("Elevated humidity — dampness risk")
            if not alerts:
                alerts.append("No obvious comfort anomaly")
            self.alerts.clear()
            for alert in alerts:
                self.alerts.addItem("•  " + alert)

        zones = self.database_rows("SELECT zone, temperature_c, humidity_percent, lux FROM sensor_readings ORDER BY timestamp_ms DESC")
        grouped: dict[str, dict] = {}
        for row in zones:
            grouped.setdefault(row["zone"] or "Unspecified", row)
        while self.zone_grid.count():
            item = self.zone_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for index, (zone_name, row) in enumerate(grouped.items()):
            card = ZoneCard(zone_name.replace("_", " ").title())
            efficiency = 100
            if row.get("temperature_c") is not None:
                efficiency -= max(0, abs(row["temperature_c"] - 23) * 3)
            if row.get("humidity_percent") is not None:
                efficiency -= max(0, abs(row["humidity_percent"] - 45))
            card.set_values(max(0, round(efficiency)), row.get("temperature_c"), row.get("humidity_percent"))
            self.zone_grid.addWidget(card, index // 4, index % 4)

        if captures:
            capture = captures[0]
            path = self.project_root / capture["image_path"]
            self.camera_preview.set_image_path(path)
            self.large_camera.set_image_path(path)
            self.capture_metadata.setText(f"Camera: {capture.get('camera_id')}\nArea: {capture.get('area')}\nCategory: {capture.get('category')}\nLighting: {capture.get('lighting')}")

        self.waste_chart.set_values(["Heating", "Cooling", "Lighting"], [18, 12, 24], ["#d99042", "#6d86ad", "#87a65a"])

        ollama_running = False
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=1)
            ollama_running = response.status_code == 200
        except requests.RequestException:
            pass
        self.ai_status.setText("●  AI online" if ollama_running else "●  AI offline")
        self.ai_status.setStyleSheet(("color:#a8d7a0" if ollama_running else "color:#f2c58d") + ";font-size:11px;padding:8px;border:none;")
        self.statusBar().showMessage(f"Database: {'connected' if self.database_path.is_file() else 'missing'}  |  Ollama: {'online' if ollama_running else 'offline'}  |  Updated {datetime.now().strftime('%H:%M:%S')}")

        report_dir = self.project_root / "ai" / "reports"
        self.reports_list.clear()
        if report_dir.is_dir():
            reports = sorted(report_dir.glob("*.json"), reverse=True)
            for report in reports[:30]:
                self.reports_list.addItem(report.name)
        if self.reports_list.count() == 0:
            self.reports_list.addItem("No reports generated yet")

    def send_chat(self) -> None:
        question = self.chat_input.text().strip()
        if not question:
            return
        self.chat_history.addItem("You: " + question)
        self.chat_history.addItem("Ergeffix: Ollama is not connected yet. No AI conclusion has been generated.")
        self.chat_input.clear()

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QScrollArea, QWidget { background:#f1f3f5; color:#26344a; font-family:'Segoe UI','Ubuntu'; }
            QListWidget#nav { border:none;background:transparent;outline:none; }
            QListWidget#nav::item { color:white;padding:12px 14px;border-radius:8px;margin:2px 0; }
            QListWidget#nav::item:selected { background:#ffffff;color:#30486a;font-weight:800; }
            QListWidget#nav::item:hover { background:#3c5a82; }
            QLineEdit { background:#fafafa;border:1px solid #d9dee5;border-radius:8px;padding:10px;color:#26344a; }
            QPushButton#primary { background:#30486a;color:white;border:none;border-radius:8px;padding:10px 14px;font-weight:700; }
            QPushButton#primary:hover { background:#3d5a83; }
            QStatusBar { background:#e7ebef;color:#69758a;border-top:1px solid #dde2e7; }
            QScrollBar:vertical { width:8px;background:transparent; }
            QScrollBar::handle:vertical { background:#bdc5cf;border-radius:4px; }
        """)
