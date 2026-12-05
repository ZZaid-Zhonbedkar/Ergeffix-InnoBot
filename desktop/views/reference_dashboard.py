from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QColor, QPainter, QPixmap, QFont
from PySide6.QtCharts import (
    QChart, QChartView, QLineSeries, QValueAxis,
    QBarSet, QBarSeries, QBarCategoryAxis,
)
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QPushButton, QStackedWidget, QStatusBar, QVBoxLayout,
    QWidget, QGridLayout, QScrollArea, QSizePolicy,
)


NAV_ITEMS = [
    ("▧", "Analysis Engine"), ("◉", "Efflux Dashboard"), ("▥", "ReportsX"),
    ("⌁", "Plotly - Charts"), ("✓", "Get It Right"), ("◌", "Ergeffix Chatbot"),
    ("ⓘ", "Info & GNU GPL"), ("‹›", "Docs & Source Code"),
    ("♧", "Energy EFFICIENCY"),
]


class CompactLineChart(QChartView):
    def __init__(self, title: str = ""):
        super().__init__()
        self.chart = QChart()
        self.chart.setBackgroundVisible(False)
        self.chart.setPlotAreaBackgroundBrush(QColor("#fffdf8"))
        self.chart.setPlotAreaBackgroundVisible(True)
        self.chart.setTitle(title)
        self.chart.setTitleFont(QFont("DejaVu Serif", 10, QFont.Bold))
        self.chart.setTitleBrush(QColor("#32405a"))
        self.chart.legend().setVisible(False)
        self.chart.legend().setFont(QFont("DejaVu Sans", 8))
        self.setChart(self.chart)
        self.setRenderHint(QPainter.Antialiasing)

    def set_series(self, values: dict[str, list[Optional[float]]]):
        self.chart.removeAllSeries()
        colors = ["#668fb2", "#d4a45f", "#9aaea1", "#bdb7a5", "#7f91a8"]
        for axis in self.chart.axes():
            self.chart.removeAxis(axis)
        axis_x = QValueAxis()
        axis_x.setGridLineColor(QColor("#ece8df"))
        axis_x.setLabelsColor(QColor("#69766f"))
        axis_x.setLabelFormat("%.0f")
        axis_y = QValueAxis()
        axis_y.setGridLineColor(QColor("#ece8df"))
        axis_y.setLabelsColor(QColor("#69766f"))
        axis_y.setLabelFormat("%.0f")
        self.chart.addAxis(axis_x, Qt.AlignBottom)
        self.chart.addAxis(axis_y, Qt.AlignLeft)
        all_values = []
        for i, (name, raw) in enumerate(values.items(), start=0):
            series = QLineSeries()
            series.setName(name)
            series.setColor(QColor(colors[i % len(colors)]))
            clean = [v for v in raw if v is not None]
            all_values.extend(clean)
            for x, y in enumerate(raw):
                if y is not None:
                    series.append(x, float(y))
            self.chart.addSeries(series)
            series.attachAxis(axis_x)
            series.attachAxis(axis_y)
        if all_values:
            low = min(all_values)
            high = max(all_values)
            spread = max(1.0, high - low)
            axis_y.setRange(low - spread * 0.15, high + spread * 0.15)


class MiniBarChart(QChartView):
    def __init__(self, title: str):
        super().__init__()
        self.chart = QChart()
        self.chart.setBackgroundVisible(False)
        self.chart.setTitle(title)
        self.chart.setTitleFont(QFont("DejaVu Serif", 10, QFont.Bold))
        self.chart.setTitleBrush(QColor("#32405a"))
        self.chart.legend().setVisible(False)
        self.setChart(self.chart)
        self.setRenderHint(QPainter.Antialiasing)

    def set_values(self, labels: list[str], values: list[float]):
        self.chart.removeAllSeries()
        for axis in self.chart.axes():
            self.chart.removeAxis(axis)
        series = QBarSeries()
        bar = QBarSet("Efficiency")
        palette = ["#4f83a8", "#a94f48", "#d7a24d", "#6b9b82"]
        for value, color in zip(values, palette):
            bar.append(value)
        bar.setColor(QColor(palette[0]))
        series.append(bar)
        self.chart.addSeries(series)
        axis_x = QBarCategoryAxis()
        axis_x.append(labels)
        axis_x.setLabelsColor(QColor("#69766f"))
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setGridLineColor(QColor("#ece8df"))
        axis_y.setLabelsColor(QColor("#69766f"))
        self.chart.addAxis(axis_x, Qt.AlignBottom)
        self.chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_x)
        series.attachAxis(axis_y)


class Gauge(QWidget):
    def __init__(self, label: str):
        super().__init__()
        self.label = label
        self.value = 0
        self.setMinimumSize(150, 128)

    def set_value(self, value: int):
        self.value = max(0, min(100, value))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        size = min(self.width() - 38, self.height() - 42)
        x = (self.width() - size) // 2
        y = 18
        rect = self.rect().adjusted(x, y, -x, -(self.height() - y - size))

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#f0ede4"))
        painter.drawEllipse(rect)

        painter.setBrush(QColor("#cfe1d3"))
        span = int(360 * 16 * self.value / 100)
        painter.drawPie(rect, 90 * 16, -span)

        inner = rect.adjusted(18, 18, -18, -18)
        painter.setBrush(QColor("#fffdfa"))
        painter.drawEllipse(inner)

        painter.setPen(QColor("#33405a"))
        painter.setFont(QFont("DejaVu Serif", 14, QFont.Bold))
        painter.drawText(inner, Qt.AlignCenter, f"{self.value}%")
        painter.setFont(QFont("DejaVu Serif", 9, QFont.Bold))
        painter.drawText(0, self.height() - 16, self.width(), 16, Qt.AlignCenter, self.label)
        painter.end()


class ZoneChip(QFrame):
    def __init__(self, name: str, efficiency: int = 0, temperature: float = 0, humidity: float = 0):
        super().__init__()
        self.setObjectName("zoneChip")
        self.setMinimumHeight(86)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 8)
        layout.setSpacing(4)
        self.title = QLabel(f"ZONE {name}: {efficiency}% EFFICIENCY")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet("color:#2e3a50;font-size:15px;font-weight:800;border:none;")
        self.values = QLabel(f"♨  {temperature:.0f}°C    ◉  {humidity:.0f}% RH")
        self.values.setAlignment(Qt.AlignCenter)
        self.values.setStyleSheet("color:#53606c;font-size:12px;border:none;")
        layout.addWidget(self.title)
        layout.addWidget(self.values)

    def set_values(self, zone: str, efficiency: int, temperature: Optional[float], humidity: Optional[float]):
        temp = "—" if temperature is None else f"{temperature:.0f}°C"
        rh = "—" if humidity is None else f"{humidity:.0f}% RH"
        self.title.setText(f"ZONE {zone}: {efficiency}% EFFICIENCY")
        self.values.setText(f"♨  {temp}    ◉  {rh}")


class Card(QFrame):
    def __init__(self, title: Optional[str] = None):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        if title:
            heading = QLabel(title)
            heading.setObjectName("cardTitle")
            heading.setFont(QFont("DejaVu Serif", 11, QFont.Bold))
            layout.addWidget(heading)
        self.body = layout


class CameraPreview(QLabel):
    def __init__(self):
        super().__init__("Waiting for camera capture")
        self.setObjectName("camera")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(210)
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


class ReferenceMainWindow(QMainWindow):
    def __init__(self, project_root: Path):
        super().__init__()
        self.project_root = project_root
        self.database_path = project_root / "data" / "ergeffix.db"
        self.ollama_url = "http://127.0.0.1:11434"
        self.setWindowTitle("Ergeffix - Intelligent Environmental Data Analysis Console")
        self.resize(1280, 720)
        self.setMinimumSize(1120, 680)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(228)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 18, 14, 14)
        side.setSpacing(4)

        brand = QLabel()
        brand.setAlignment(Qt.AlignCenter)
        brand.setObjectName("brand")
        brand.setFixedHeight(76)
        logo_path = self.project_root / "desktop" / "assets" / "ergeffix-logo.png"
        logo = QPixmap(str(logo_path))
        if not logo.isNull():
            brand.setPixmap(logo.scaled(196, 76, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            brand.setText("ERGEFFIX")
        side.addWidget(brand)
        side.addSpacing(15)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        for icon, name in NAV_ITEMS:
            item = QListWidgetItem(f"  {icon}    {name}")
            item.setSizeHint(QSize(180, 43))
            self.nav.addItem(item)
        self.nav.setCurrentRow(0)
        self.nav.currentRowChanged.connect(self.show_page)
        side.addWidget(self.nav)
        side.addSpacing(10)

        connected = QLabel("Connected:")
        connected.setObjectName("connected")
        side.addWidget(connected)
        self.connection_status = QLabel("Database • Camera • AI")
        self.connection_status.setObjectName("connection")
        side.addWidget(self.connection_status)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._overview_page())
        self.pages.addWidget(self._efflux_page())
        self.pages.addWidget(self._reports_page())
        self.pages.addWidget(self._charts_page())
        self.pages.addWidget(self._right_page())
        self.pages.addWidget(self._chat_page())
        self.pages.addWidget(self._info_page())
        self.pages.addWidget(self._docs_page())
        self.pages.addWidget(self._efficiency_page())

        root.addWidget(sidebar)
        root.addWidget(self.pages, 1)

        status = QStatusBar()
        self.setStatusBar(status)
        self.statusBar().setFixedHeight(24)

        timer = QTimer(self)
        timer.timeout.connect(self.refresh_data)
        timer.start(3000)

        self._apply_theme()
        self.refresh_data()

    def _header(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        heading = QLabel(title)
        heading.setFont(QFont("DejaVu Serif", 16, QFont.Bold))
        heading.setStyleSheet("color:#32405a;border:none;")
        sub = QLabel(subtitle)
        sub.setStyleSheet("color:#7b817c;border:none;font-size:10px;")
        layout.addWidget(heading)
        layout.addWidget(sub)
        return box

    def _overview_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.setSpacing(10)

        top_header = QHBoxLayout()
        top_header.addWidget(self._header("Analysis Engine", "UN SDG 12 — Responsible Consumption and Production"))
        top_header.addStretch()
        self.ai_status = QLabel("● AI Offline")
        self.ai_status.setObjectName("statusPill")
        top_header.addWidget(self.ai_status)
        layout.addLayout(top_header)

        chips = QGridLayout()
        chips.setSpacing(8)
        self.zone_chips = []
        for i in range(4):
            chip = ZoneChip(chr(65 + i), 0, 0, 0)
            self.zone_chips.append(chip)
            chips.addWidget(chip, 0, i)
        layout.addLayout(chips)

        search = QLineEdit()
        search.setPlaceholderText("Search Zone / Filter Data")
        search.setObjectName("search")
        layout.addWidget(search)

        chart_card = Card("Plotly - Dynamic Analysis (LDR / DHT data)")
        chart_card.setMinimumHeight(236)
        self.main_chart = CompactLineChart()
        chart_card.body.addWidget(self.main_chart)
        layout.addWidget(chart_card)

        lower = QHBoxLayout()
        lower.setSpacing(10)

        gauge_card = Card("Aggregate Efficiency Zone")
        gauge_card.setMinimumHeight(180)
        self.zone_gauge = Gauge("Zone A")
        gauge_card.body.addWidget(self.zone_gauge)

        waste_card = Card("Energy Wastage by Zone")
        waste_card.setMinimumHeight(180)
        waste_card.body.addWidget(QLabel("(Qwen 2.5 local model prediction)"))
        waste_card.body.setSpacing(2)
        self.waste_chart = MiniBarChart("Zone load waste")
        waste_card.body.addWidget(self.waste_chart)

        lower.addWidget(gauge_card, 1)
        lower.addWidget(waste_card, 2)
        layout.addLayout(lower)

        scroll.setWidget(page)
        return scroll

    def _efflux_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Efflux Dashboard", "Camera captures and environmental measurements"))

        grid = QGridLayout()
        camera_card = Card("Live Camera")
        self.camera_preview = CameraPreview()
        camera_card.body.addWidget(self.camera_preview)
        grid.addWidget(camera_card, 0, 0, 1, 2)

        sensor_card = Card("Latest Sensor Reading")
        self.sensor_reading = QLabel("No sensor data")
        self.sensor_reading.setObjectName("reading")
        self.sensor_reading.setWordWrap(True)
        sensor_card.body.addWidget(self.sensor_reading)
        grid.addWidget(sensor_card, 1, 0)

        capture_card = Card("Capture Metadata")
        self.capture_metadata = QLabel("No camera capture")
        self.capture_metadata.setObjectName("reading")
        self.capture_metadata.setWordWrap(True)
        capture_card.body.addWidget(self.capture_metadata)
        grid.addWidget(capture_card, 1, 1)
        layout.addLayout(grid)
        layout.addStretch()
        return page

    def _reports_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("ReportsX", "AI reports and archived analysis"))
        card = Card("Available Reports")
        self.reports_list = QListWidget()
        self.reports_list.setObjectName("plainList")
        card.body.addWidget(self.reports_list)
        layout.addWidget(card)
        return page

    def _charts_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Plotly - Charts", "Temperature, humidity and lighting trends"))
        grid = QGridLayout()
        self.temp_chart = CompactLineChart("Temperature")
        self.humidity_chart = CompactLineChart("Humidity")
        self.light_chart = CompactLineChart("Lighting")
        grid.addWidget(self.temp_chart, 0, 0)
        grid.addWidget(self.humidity_chart, 0, 1)
        grid.addWidget(self.light_chart, 1, 0, 1, 2)
        layout.addLayout(grid)
        return page

    def _right_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Get It Right", "Evidence, uncertainty and safe verification"))
        card = Card("Verification Checklist")
        for text in [
            "Confirm sensor calibration before lux interpretation",
            "Verify BEE sticker text before compliance conclusions",
            "Do not infer electrical efficiency without input/output power",
            "Escalate visible smoke, fire or exposed electrical danger",
        ]:
            item = QListWidgetItem("•  " + text)
            item.setForeground(QColor("#59655d"))
            card.body.addWidget(item) if False else None
            label = QLabel("•  " + text)
            label.setStyleSheet("color:#59655d;border:none;")
            card.body.addWidget(label)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _chat_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Ergeffix Chatbot", "Powered by local Ollama models"))
        chat = Card("Ergeffix Chatbot")
        self.chat_history = QListWidget()
        self.chat_history.setObjectName("chat")
        self.chat_history.addItem("Ergeffix: Ollama is offline. No AI conclusion has been generated.")
        chat.body.addWidget(self.chat_history)
        row = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setObjectName("chatInput")
        self.chat_input.setPlaceholderText("Ask Ergeffix chat...")
        send = QPushButton("Send")
        send.setObjectName("send")
        send.clicked.connect(self.send_chat)
        row.addWidget(self.chat_input)
        row.addWidget(send)
        chat.body.addLayout(row)
        layout.addWidget(chat)
        return page

    def _info_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Info & GNU GPL", "Project information"))
        card = Card("Ergeffix")
        card.body.addWidget(QLabel("Local environmental monitoring, image capture and AI-assisted engineering analysis."))
        card.body.addWidget(QLabel("AI findings are advisory and require human verification."))
        layout.addWidget(card)

        license_card = Card("GNU General Public License v3")
        license_card.body.addWidget(QLabel("Copyright (C) 2026 Zaid Zhonbedkar"))
        license_card.body.addWidget(QLabel("Licensed under GPL-3.0-or-later. No warranty is provided."))
        license_card.body.addWidget(QLabel("Source and license: GNU GPL v3 — https://www.gnu.org/licenses/gpl-3.0.html"))
        license_card.body.addWidget(QLabel("Complete project terms are available in LICENSE."))
        layout.addWidget(license_card)

        layout.addStretch()
        return page

    def _docs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Docs & Source Code", "Project documentation"))
        card = Card("Documentation")
        docs = QListWidget()
        docs.setObjectName("plainList")
        for name in ["README.md", "docs/HARDWARE_PIN_MAP.md", "docs/ESP32_CAM_WIRING_AND_OTA.md", "python/mcp_server/README.md"]:
            docs.addItem(name)
        card.body.addWidget(docs)
        layout.addWidget(card)
        return page

    def _efficiency_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 12)
        layout.addWidget(self._header("Energy Efficiency", "Zone efficiency and optimization"))
        grid = QGridLayout()
        self.eff_chips = []
        for i in range(4):
            chip = ZoneChip(chr(65 + i), 0, 0, 0)
            self.eff_chips.append(chip)
            grid.addWidget(chip, 0, i)
        layout.addLayout(grid)
        layout.addWidget(Card("Optimization Actions"))
        layout.addStretch()
        return page

    def show_page(self, index: int):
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

    def refresh_data(self):
        sensors = self.database_rows("SELECT * FROM sensor_readings ORDER BY timestamp_ms DESC LIMIT 40")
        captures = self.database_rows("SELECT * FROM camera_captures ORDER BY timestamp_ms DESC LIMIT 20")

        grouped: dict[str, dict] = {}
        for row in sensors:
            grouped.setdefault(row.get("zone") or "Unspecified", row)

        if not grouped:
            for i in range(4):
                if i < len(self.zone_chips):
                    self.zone_chips[i].set_values(chr(65 + i), 0, None, None)
                    self.eff_chips[i].set_values(chr(65 + i), 0, None, None)
        else:
            names = list(grouped.keys())
            for i in range(4):
                if i < len(names):
                    name = names[i]
                    row = grouped[name]
                    temp = row.get("temperature_c")
                    humidity = row.get("humidity_percent")
                    efficiency = 100
                    if temp is not None:
                        efficiency -= max(0, abs(temp - 23) * 3)
                    if humidity is not None:
                        efficiency -= max(0, abs(humidity - 45))
                    efficiency = max(0, min(100, round(efficiency)))
                    zone_label = chr(65 + i)
                    self.zone_chips[i].set_values(zone_label, efficiency, temp, humidity)
                    self.eff_chips[i].set_values(zone_label, efficiency, temp, humidity)
                else:
                    zone_label = chr(65 + i)
                    self.zone_chips[i].set_values(zone_label, 0, None, None)
                    self.eff_chips[i].set_values(zone_label, 0, None, None)

            latest = sensors[0]
            temp = latest.get("temperature_c")
            humidity = latest.get("humidity_percent")
            lux = latest.get("lux")
            efficiency = 100
            if temp is not None:
                efficiency -= max(0, abs(temp - 23) * 3)
            if humidity is not None:
                efficiency -= max(0, abs(humidity - 45))
            efficiency = max(0, min(100, round(efficiency)))
            self.zone_gauge.set_value(efficiency)
            self.zone_gauge.label = f"Zone {names[0][0:1].upper()}"

            chronological = list(reversed(sensors))
            temperatures = [row.get("temperature_c") for row in chronological]
            humidities = [row.get("humidity_percent") for row in chronological]
            lux_values = [row.get("lux") for row in chronological]
            self.main_chart.set_series({"Temperature": temperatures, "Humidity": humidities})
            self.temp_chart.set_series({"Temperature": temperatures})
            self.humidity_chart.set_series({"Humidity": humidities})
            self.light_chart.set_series({"Lighting": lux_values})

            self.sensor_reading.setText(
                f"Zone: {latest.get('zone') or 'Unspecified'}\n"
                f"Temperature: {temp:.1f} °C\nHumidity: {humidity:.1f} %RH\n"
                f"Lux: {lux:.1f}" if lux is not None else "Measured lux value unavailable"
            )

            zones = list(grouped.keys())[:4]
            waste = []
            for name in zones:
                row = grouped[name]
                score = 100
                if row.get("temperature_c") is not None:
                    score -= max(0, abs(row["temperature_c"] - 23) * 3)
                waste.append(max(0, min(100, round(score))))
            waste += [0] * (4 - len(waste))
            self.waste_chart.set_values([chr(65 + i) for i in range(4)], waste)

        if captures:
            capture = captures[0]
            path = self.project_root / capture["image_path"]
            self.camera_preview.set_image_path(path)
            self.capture_metadata.setText(
                f"Camera: {capture.get('camera_id')}\n"
                f"Area: {capture.get('area')}\n"
                f"Category: {capture.get('category')}\n"
                f"Lighting: {capture.get('lighting')}"
            )

        report_dir = self.project_root / "ai" / "reports"
        self.reports_list.clear()
        if report_dir.is_dir():
            reports = sorted(report_dir.glob("*.json"), reverse=True)
            for report in reports[:30]:
                self.reports_list.addItem(report.name)
        if self.reports_list.count() == 0:
            self.reports_list.addItem("No reports generated yet")

        ollama_running = False
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=1)
            ollama_running = response.status_code == 200
        except requests.RequestException:
            pass
        self.ai_status.setText("● AI Online" if ollama_running else "● AI Offline")
        self.ai_status.setStyleSheet(
            "color:#4d7e5b;background:#eef4ea;border:1px solid #d5dfcf;border-radius:10px;padding:5px 10px;"
            if ollama_running else
            "color:#9a7a50;background:#f4efe6;border:1px solid #ddd2bd;border-radius:10px;padding:5px 10px;"
        )
        self.connection_status.setText("Database • Camera • " + ("AI Online" if ollama_running else "AI Offline"))
        self.statusBar().showMessage(
            f"Database {'connected' if self.database_path.is_file() else 'missing'}  •  "
            f"Backend 8780  •  Ollama {'online' if ollama_running else 'offline'}  •  "
            f"Updated {datetime.now().strftime('%H:%M:%S')}"
        )

    def send_chat(self):
        question = self.chat_input.text().strip()
        if not question:
            return
        self.chat_history.addItem("You: " + question)
        self.chat_history.addItem("Ergeffix: Ollama is offline. No AI conclusion has been generated.")
        self.chat_input.clear()

    def _apply_theme(self):
        self.setStyleSheet("""
            QMainWindow, QScrollArea, QWidget {
                background:#f4f1e9; color:#32405a;
                font-family:'DejaVu Sans','Noto Sans','Segoe UI'; font-size:11px;
            }
            #sidebar { background:#314565; border:none; }
            #brand { color:#ffffff; border:none; padding:4px; }
            QListWidget#nav { background:transparent; border:none; outline:none; }
            QListWidget#nav::item {
                color:#e9edf3; border:none; border-radius:18px;
                padding:10px 10px; margin:2px 4px;
                font-family:'DejaVu Serif','Noto Serif'; font-size:12px;
            }
            QListWidget#nav::item:selected {
                background:#d7ad63; color:#303e56; font-weight:700;
            }
            QListWidget#nav::item:hover { background:#40587a; color:#ffffff; }
            QLabel#connected { color:#b8c4d4; font-size:9px; margin-left:10px; }
            QLabel#connection { color:#eef1f5; font-size:9px; margin-left:10px; }
            #zoneChip, #card {
                background:#fffdfa; border:1px solid #e7e0d2; border-radius:9px;
            }
            QLabel#cardTitle { color:#32405a; }
            QLineEdit#search, QLineEdit#chatInput {
                background:#fffdfa; border:1px solid #e3ddcf; border-radius:7px;
                padding:8px 10px; color:#59645a;
            }
            QLabel#camera {
                background:#26384f; color:#cbd3dc; border-radius:7px;
            }
            QListWidget#plainList, QListWidget#chat {
                background:transparent; border:none; outline:none;
            }
            QListWidget#plainList::item, QListWidget#chat::item {
                border-bottom:1px solid #ebe5d8; padding:8px;
            }
            QPushButton#send {
                background:#d7ad63; color:#303e56; border:none;
                border-radius:7px; padding:8px 14px; font-weight:700;
            }
            QStatusBar { background:#ebe7dc; color:#70766f; border-top:1px solid #ded7c7; }
            QScrollBar:vertical { width:7px; background:transparent; }
            QScrollBar::handle:vertical { background:#c8c1b2; border-radius:3px; }
        """)
