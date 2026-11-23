
import sys
import json

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtCharts import (
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QValueAxis,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QStackedWidget,
    QLineEdit,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QMessageBox,
)

from soil_core import SoilSample, analyze_sample
from services.qwen_service import QwenService, QwenServiceError


APP_NAME = "SoilMineralAI"
AI_MODEL_NAME = "ergeffix-soil-analyst:latest"


APP_STYLE = """
QMainWindow, QWidget {
    font-family: "Segoe UI";
    font-size: 13px;
    color: #20372a;
}

QMainWindow {
    background: #f3f7f1;
}

QWidget#sidebar {
    background: #173d2a;
    min-width: 220px;
    max-width: 220px;
}

QLabel#brand {
    color: #ffffff;
    font-size: 23px;
    font-weight: 800;
}

QLabel#brandSubtitle {
    color: #b9d8c2;
    font-size: 11px;
}

QPushButton#navButton {
    text-align: left;
    padding: 13px 15px;
    color: #e0efe4;
    background: transparent;
    border: none;
    border-radius: 9px;
    font-weight: 600;
}

QPushButton#navButton:hover {
    background: #28583c;
}

QPushButton#navButton[active="true"] {
    color: #173d2a;
    background: #b8edc5;
}

QLabel#pageTitle {
    font-size: 26px;
    font-weight: 800;
    color: #173d2a;
}

QLabel#pageSubtitle {
    color: #718174;
    font-size: 13px;
}

QFrame#card {
    background: #ffffff;
    border: 1px solid #e0e9de;
    border-radius: 14px;
}

QLabel#cardTitle {
    color: #718174;
    font-size: 12px;
    font-weight: 600;
}

QLabel#metric {
    color: #173d2a;
    font-size: 27px;
    font-weight: 800;
}

QLabel#sectionTitle {
    font-size: 17px;
    font-weight: 750;
    color: #173d2a;
}

QLabel#muted {
    color: #748376;
}

QLineEdit, QComboBox, QDoubleSpinBox {
    background: #ffffff;
    border: 1px solid #d4e1d2;
    border-radius: 7px;
    padding: 8px;
    min-height: 20px;
}

QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #32975a;
}

QPushButton#primaryButton {
    background: #23834a;
    color: #ffffff;
    padding: 11px 16px;
    border: none;
    border-radius: 8px;
    font-weight: 700;
}

QPushButton#primaryButton:hover {
    background: #2b9957;
}

QPushButton#secondaryButton {
    background: #e7f1e5;
    color: #205536;
    padding: 10px 14px;
    border: 1px solid #d1e4d0;
    border-radius: 8px;
    font-weight: 600;
}

QPushButton#secondaryButton:hover {
    background: #d8ead7;
}

QWidget#aiPage {
    background: #101b17;
    color: #e8f5ec;
}

QFrame#aiCard {
    background: #192820;
    border: 1px solid #2d4536;
    border-radius: 14px;
}

QLabel#aiTitle {
    color: #8be0a5;
    font-size: 25px;
    font-weight: 800;
}

QLabel#aiSubtitle {
    color: #afc4b5;
}

QPlainTextEdit#aiChat, QPlainTextEdit#aiInput {
    background: #111c16;
    color: #e8f5ec;
    border: 1px solid #35513e;
    border-radius: 10px;
    padding: 12px;
    selection-background-color: #287c49;
}

QPushButton#aiButton {
    background: #23834a;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 11px 18px;
    font-weight: 700;
}

QPushButton#aiButton:hover {
    background: #2e9b5a;
}

QPushButton#aiButton:disabled {
    background: #3a5142;
    color: #aab9ae;
}

QPushButton#aiSecondary {
    background: #304337;
    color: #e8f5ec;
    border: none;
    border-radius: 9px;
    padding: 10px 14px;
}

QPushButton#aiSecondary:hover {
    background: #405a49;
}

QScrollArea {
    border: none;
    background: transparent;
}
"""


def make_card(title, value, description=""):
    """Create a reusable dashboard metric card."""
    card = QFrame()
    card.setObjectName("card")

    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(7)

    title_label = QLabel(title)
    title_label.setObjectName("cardTitle")

    value_label = QLabel(value)
    value_label.setObjectName("metric")

    description_label = QLabel(description)
    description_label.setObjectName("muted")
    description_label.setWordWrap(True)

    layout.addWidget(title_label)
    layout.addWidget(value_label)
    layout.addWidget(description_label)
    layout.addStretch()

    return card, value_label, description_label


class AIWorker(QThread):
    """Run the local Ollama request outside the GUI thread."""

    response_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, question, sample_context=None, parent=None):
        super().__init__(parent)
        self.question = question
        self.sample_context = sample_context or {}

    def run(self):
        try:
            service = QwenService()
            answer = service.ask(
                self.question,
                sample_context=self.sample_context,
            )
            self.response_ready.emit(answer)

        except QwenServiceError as error:
            self.error_occurred.emit(str(error))

        except Exception as error:
            self.error_occurred.emit(
                f"{type(error).__name__}: {error}"
            )


class SoilMineralApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"{APP_NAME} | Ergeffix Soil Analyst")
        self.resize(1320, 850)
        self.setMinimumSize(1000, 680)
        self.setStyleSheet(APP_STYLE)

        self.latest_analysis = None
        self.latest_sample_data = None
        self.ai_conversation = []
        self.ai_worker = None
        self.nav_buttons = []

        self.soil_inputs = {}

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        right_side = QWidget()
        right_layout = QVBoxLayout(right_side)
        right_layout.setContentsMargins(26, 22, 26, 22)
        right_layout.setSpacing(18)

        self.header_title = QLabel("Overview")
        self.header_title.setObjectName("pageTitle")

        self.header_subtitle = QLabel(
            "Soil fertility insights, sample analysis and local AI."
        )
        self.header_subtitle.setObjectName("pageSubtitle")

        right_layout.addWidget(self.header_title)
        right_layout.addWidget(self.header_subtitle)

        self.pages = QStackedWidget()
        right_layout.addWidget(self.pages, 1)

        main_layout.addWidget(right_side, 1)

        self.add_pages()
        self.navigate(0)

    # ---------------------------------------------------------
    # SIDEBAR AND NAVIGATION
    # ---------------------------------------------------------

    def create_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 24, 16, 20)
        layout.setSpacing(9)

        brand = QLabel("🌱 SoilMineralAI")
        brand.setObjectName("brand")
        brand.setWordWrap(True)

        subtitle = QLabel("ERGEFFIX AGRICULTURAL INTELLIGENCE")
        subtitle.setObjectName("brandSubtitle")
        subtitle.setWordWrap(True)

        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(28)

        navigation = [
            ("▦   Overview", 0),
            ("⌁   Soil Analysis", 1),
            ("✦   Ergeffix AI", 2),
            ("◷   Sample History", 3),
            ("⚙   Reports & Settings", 4),
        ]

        for label, index in navigation:
            button = QPushButton(label)
            button.setObjectName("navButton")
            button.setProperty("active", False)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, i=index: self.navigate(i)
            )
            layout.addWidget(button)
            self.nav_buttons.append(button)

        layout.addStretch()

        footer = QLabel(
            "LOCAL AI WORKSPACE\n"
            "Ollama • PySide6\n\n"
            "Screening results are estimates,\n"
            "not certified laboratory advice."
        )
        footer.setObjectName("brandSubtitle")
        footer.setWordWrap(True)
        layout.addWidget(footer)

        return sidebar

    def add_pages(self):
        self.pages.addWidget(self.create_dashboard())
        self.pages.addWidget(self.create_soil_analysis())
        self.pages.addWidget(self.create_ai_workspace())
        self.pages.addWidget(
            self.create_placeholder(
                "Sample History",
                "Your analyses from this session will be listed here.",
                "Run a soil analysis to begin building your session history.",
            )
        )
        self.pages.addWidget(
            self.create_placeholder(
                "Reports & Settings",
                "SoilMineralAI workspace settings",
                "Report export and persistent database storage will be added "
                "in a later step. Your current analysis can be reviewed "
                "in the Soil Analysis screen.",
            )
        )

    def navigate(self, index):
        self.pages.setCurrentIndex(index)

        titles = [
            ("Overview", "Your soil intelligence workspace at a glance."),
            ("Soil Analysis", "Enter measurements and review a soil screening."),
            ("Ergeffix AI", "Ask your locally running soil-analysis model."),
            ("Sample History", "Review analyses created in this session."),
            ("Reports & Settings", "Workspace information and future settings."),
        ]

        title, subtitle = titles[index]
        self.header_title.setText(title)
        self.header_subtitle.setText(subtitle)

        for i, button in enumerate(self.nav_buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

    # ---------------------------------------------------------
    # OVERVIEW DASHBOARD
    # ---------------------------------------------------------

    def create_dashboard(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        welcome = QFrame()
        welcome.setObjectName("card")
        welcome_layout = QVBoxLayout(welcome)
        welcome_layout.setContentsMargins(24, 22, 24, 22)

        welcome_title = QLabel("Understand your soil. Grow smarter.")
        welcome_title.setObjectName("sectionTitle")

        welcome_text = QLabel(
            "Analyze soil measurements, explore nutrient levels, and ask "
            "Ergeffix Soil Analyst to explain the results. Your AI runs "
            "locally through Ollama on your computer."
        )
        welcome_text.setWordWrap(True)
        welcome_text.setObjectName("muted")

        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(welcome_text)

        layout.addWidget(welcome)

        metrics = QGridLayout()
        metrics.setSpacing(14)

        self.dashboard_sample_value = QLabel("0")
        self.dashboard_ph_value = QLabel("—")
        self.dashboard_npk_value = QLabel("—")
        self.dashboard_ai_value = QLabel("LOCAL")

        metric_specs = [
            ("Samples analyzed", self.dashboard_sample_value, "This session"),
            ("Latest pH", self.dashboard_ph_value, "Acidity / alkalinity"),
            ("Latest NPK", self.dashboard_npk_value, "N · P · K measurements"),
            ("AI workspace", self.dashboard_ai_value, "Ollama model"),
        ]

        self.session_sample_count = 0

        for i, (title, value_label, description) in enumerate(metric_specs):
            card = QFrame()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(17, 16, 17, 16)

            title_label = QLabel(title)
            title_label.setObjectName("cardTitle")

            value_label.setObjectName("metric")

            description_label = QLabel(description)
            description_label.setObjectName("muted")

            card_layout.addWidget(title_label)
            card_layout.addWidget(value_label)
            card_layout.addWidget(description_label)
            card_layout.addStretch()

            metrics.addWidget(card, 0, i)

        layout.addLayout(metrics)

        quick_card = QFrame()
        quick_card.setObjectName("card")
        quick_layout = QVBoxLayout(quick_card)
        quick_layout.setContentsMargins(20, 18, 20, 18)
        quick_layout.setSpacing(12)

        quick_title = QLabel("Quick actions")
        quick_title.setObjectName("sectionTitle")
        quick_layout.addWidget(quick_title)

        analyze_button = QPushButton("＋  Analyze a soil sample")
        analyze_button.setObjectName("primaryButton")
        analyze_button.clicked.connect(lambda: self.navigate(1))

        ai_button = QPushButton("✦  Ask Ergeffix Soil Analyst")
        ai_button.setObjectName("secondaryButton")
        ai_button.clicked.connect(lambda: self.navigate(2))

        quick_layout.addWidget(analyze_button)
        quick_layout.addWidget(ai_button)

        layout.addWidget(quick_card)

        note = QLabel(
            "Note: Soil interpretation depends on test methods, units, "
            "crop requirements, soil conditions and regional guidance."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)

        layout.addStretch()
        return page

    # ---------------------------------------------------------
    # SOIL ANALYSIS PAGE
    # ---------------------------------------------------------

    def create_soil_analysis(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(14)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 10, 8)
        content_layout.setSpacing(16)

        form_card = QFrame()
        form_card.setObjectName("card")

        form_outer = QVBoxLayout(form_card)
        form_outer.setContentsMargins(20, 18, 20, 20)
        form_outer.setSpacing(14)

        form_title = QLabel("Soil sample measurements")
        form_title.setObjectName("sectionTitle")
        form_outer.addWidget(form_title)

        form_description = QLabel(
            "Enter values from your soil test. Check that the units match "
            "the laboratory report before interpreting the results."
        )
        form_description.setObjectName("muted")
        form_description.setWordWrap(True)
        form_outer.addWidget(form_description)

        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(12)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow
        )

        self.sample_name_input = QLineEdit()
        self.sample_name_input.setPlaceholderText("e.g. Field A - North")

        self.crop_input = QComboBox()
        self.crop_input.setEditable(True)
        self.crop_input.addItems([
            "General",
            "Rice",
            "Wheat",
            "Maize",
            "Tomato",
            "Potato",
            "Cotton",
            "Soybean",
            "Sugarcane",
            "Other",
        ])

        self.texture_input = QComboBox()
        self.texture_input.addItems([
            "Loam",
            "Sandy",
            "Clay",
            "Silty",
            "Sandy loam",
            "Clay loam",
            "Unknown",
        ])

        form.addRow("Sample name", self.sample_name_input)
        form.addRow("Target crop", self.crop_input)
        form.addRow("Soil texture", self.texture_input)

        self.soil_inputs = {}

        self.add_numeric_input(
            form, "pH", "ph", 0, 14, 6.5, 0.1
        )
        self.add_numeric_input(
            form, "Nitrogen (mg/kg)", "nitrogen_mg_kg",
            0, 1000000, 40, 1
        )
        self.add_numeric_input(
            form, "Phosphorus (mg/kg)", "phosphorus_mg_kg",
            0, 1000000, 15, 1
        )
        self.add_numeric_input(
            form, "Potassium (mg/kg)", "potassium_mg_kg",
            0, 1000000, 120, 1
        )
        self.add_numeric_input(
            form, "Organic matter (%)", "organic_matter_pct",
            0, 100, 3, 0.1
        )
        self.add_numeric_input(
            form, "Moisture (%)", "moisture_pct",
            0, 100, 35, 0.5
        )
        self.add_numeric_input(
            form, "Electrical conductivity (dS/m)", "ec_ds_m",
            0, 1000000, 0.5, 0.1
        )

        form_outer.addLayout(form)

        action_row = QHBoxLayout()

        analyze_button = QPushButton("Analyze sample")
        analyze_button.setObjectName("primaryButton")
        analyze_button.clicked.connect(self.run_soil_analysis)

        reset_button = QPushButton("Reset values")
        reset_button.setObjectName("secondaryButton")
        reset_button.clicked.connect(self.reset_soil_inputs)

        ask_ai_button = QPushButton("Ask AI about this sample")
        ask_ai_button.setObjectName("secondaryButton")
        ask_ai_button.clicked.connect(self.ask_ai_about_latest_sample)

        action_row.addWidget(analyze_button)
        action_row.addWidget(reset_button)
        action_row.addWidget(ask_ai_button)

        form_outer.addLayout(action_row)
        content_layout.addWidget(form_card)

        results_card = QFrame()
        results_card.setObjectName("card")
        results_layout = QVBoxLayout(results_card)
        results_layout.setContentsMargins(20, 18, 20, 20)
        results_layout.setSpacing(12)

        results_title = QLabel("Screening results")
        results_title.setObjectName("sectionTitle")
        results_layout.addWidget(results_title)

        self.analysis_status = QLabel(
            "Enter your sample measurements and select Analyze sample."
        )
        self.analysis_status.setObjectName("muted")
        self.analysis_status.setWordWrap(True)
        results_layout.addWidget(self.analysis_status)

        self.results_text = QPlainTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMinimumHeight(190)
        self.results_text.setPlaceholderText(
            "Your soil screening summary will appear here."
        )
        results_layout.addWidget(self.results_text)

        chart_title = QLabel("NPK measurement comparison")
        chart_title.setObjectName("sectionTitle")
        results_layout.addWidget(chart_title)

        self.npk_set = QBarSet("Measured values")
        self.npk_set.append([40, 15, 120])

        self.npk_series = QBarSeries()
        self.npk_series.append(self.npk_set)

        self.npk_chart = QChart()
        self.npk_chart.addSeries(self.npk_series)
        self.npk_chart.setTitle(
            "Nitrogen, phosphorus and potassium (mg/kg)"
        )
        self.npk_chart.setAnimationOptions(
            QChart.AnimationOption.SeriesAnimations
        )
        self.npk_chart.legend().setVisible(True)

        self.npk_axis_x = QBarCategoryAxis()
        self.npk_axis_x.append(["Nitrogen", "Phosphorus", "Potassium"])
        self.npk_chart.addAxis(
            self.npk_axis_x,
            Qt.AlignmentFlag.AlignBottom
        )
        self.npk_series.attachAxis(self.npk_axis_x)

        self.npk_axis_y = QValueAxis()
        self.npk_axis_y.setTitleText("Measured value (mg/kg)")
        self.npk_axis_y.setRange(0, 150)
        self.npk_chart.addAxis(
            self.npk_axis_y,
            Qt.AlignmentFlag.AlignLeft
        )
        self.npk_series.attachAxis(self.npk_axis_y)

        self.npk_chart_view = QChartView(self.npk_chart)
        self.npk_chart_view.setRenderHint(
            self.npk_chart_view.renderHints()
        )
        self.npk_chart_view.setMinimumHeight(290)
        results_layout.addWidget(self.npk_chart_view)

        chart_note = QLabel(
            "The chart compares raw measurements. It does not mean the "
            "nutrients can be compared directly for crop sufficiency; "
            "interpretation requires appropriate test methods and standards."
        )
        chart_note.setObjectName("muted")
        chart_note.setWordWrap(True)
        results_layout.addWidget(chart_note)

        content_layout.addWidget(results_card)
        content_layout.addStretch()

        scroll.setWidget(content)
        page_layout.addWidget(scroll)

        return page

    def add_numeric_input(
        self, form, label, key, minimum, maximum, default, step
    ):
        widget = QDoubleSpinBox()
        widget.setRange(minimum, maximum)
        widget.setValue(default)
        widget.setSingleStep(step)
        widget.setDecimals(2 if step < 1 else 0)
        widget.setKeyboardTracking(False)

        self.soil_inputs[key] = widget
        form.addRow(label, widget)

    def reset_soil_inputs(self):
        defaults = {
            "ph": 6.5,
            "nitrogen_mg_kg": 40,
            "phosphorus_mg_kg": 15,
            "potassium_mg_kg": 120,
            "organic_matter_pct": 3,
            "moisture_pct": 35,
            "ec_ds_m": 0.5,
        }

        self.sample_name_input.clear()
        self.crop_input.setCurrentIndex(0)
        self.texture_input.setCurrentText("Loam")

        for key, value in defaults.items():
            self.soil_inputs[key].setValue(value)

        self.analysis_status.setText("Values reset.")
        self.results_text.clear()

    def run_soil_analysis(self):
        try:
            sample = SoilSample(
                sample_name=(
                    self.sample_name_input.text().strip()
                    or "Unnamed sample"
                ),
                crop=self.crop_input.currentText().strip() or "General",
                soil_texture=self.texture_input.currentText(),
                ph=self.soil_inputs["ph"].value(),
                nitrogen_mg_kg=self.soil_inputs[
                    "nitrogen_mg_kg"
                ].value(),
                phosphorus_mg_kg=self.soil_inputs[
                    "phosphorus_mg_kg"
                ].value(),
                potassium_mg_kg=self.soil_inputs[
                    "potassium_mg_kg"
                ].value(),
                organic_matter_pct=self.soil_inputs[
                    "organic_matter_pct"
                ].value(),
                moisture_pct=self.soil_inputs[
                    "moisture_pct"
                ].value(),
                ec_ds_m=self.soil_inputs["ec_ds_m"].value(),
            )

            result = analyze_sample(sample)

            self.latest_analysis = result
            self.latest_sample_data = {
                "sample_name": sample.sample_name,
                "crop": sample.crop,
                "soil_texture": sample.soil_texture,
                "ph": sample.ph,
                "nitrogen_mg_kg": sample.nitrogen_mg_kg,
                "phosphorus_mg_kg": sample.phosphorus_mg_kg,
                "potassium_mg_kg": sample.potassium_mg_kg,
                "organic_matter_pct": sample.organic_matter_pct,
                "moisture_pct": sample.moisture_pct,
                "ec_ds_m": sample.ec_ds_m,
            }

            self.analysis_status.setText(
                f"Analysis complete for {sample.sample_name}."
            )

            self.results_text.setPlainText(
                self.format_analysis_result(result)
            )

            n = sample.nitrogen_mg_kg
            p = sample.phosphorus_mg_kg
            k = sample.potassium_mg_kg

            self.npk_set.replace(0, n)
            self.npk_set.replace(1, p)
            self.npk_set.replace(2, k)

            highest = max(n, p, k, 1)
            self.npk_axis_y.setRange(0, highest * 1.2)

            self.session_sample_count += 1
            self.dashboard_sample_value.setText(
                str(self.session_sample_count)
            )
            self.dashboard_ph_value.setText(f"{sample.ph:.2f}")
            self.dashboard_npk_value.setText(
                f"{n:g} / {p:g} / {k:g}"
            )

        except Exception as error:
            QMessageBox.warning(
                self,
                "Soil analysis failed",
                f"Could not analyze this sample:\n\n{error}",
            )

    @staticmethod
    def format_analysis_result(result):
        if isinstance(result, dict):
            return "\n\n".join(
                f"{key}\n{value}"
                for key, value in result.items()
            )

        return str(result)

    # ---------------------------------------------------------
    # ERGEFFIX SOIL ANALYST AI WORKSPACE
    # ---------------------------------------------------------

    def create_ai_workspace(self):
        page = QWidget()
        page.setObjectName("aiPage")

        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        header = QFrame()
        header.setObjectName("aiCard")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(20, 18, 20, 18)

        title = QLabel("✦ Ergeffix Soil Analyst")
        title.setObjectName("aiTitle")

        subtitle = QLabel(
            f"Private local AI • Ollama model: {AI_MODEL_NAME}"
        )
        subtitle.setObjectName("aiSubtitle")
        subtitle.setWordWrap(True)

        self.ai_status = QLabel("● Ready to connect to local Ollama")
        self.ai_status.setStyleSheet("color: #8be0a5;")

        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        header_layout.addWidget(self.ai_status)

        root.addWidget(header)

        chat_panel = QFrame()
        chat_panel.setObjectName("aiCard")
        chat_layout = QVBoxLayout(chat_panel)
        chat_layout.setContentsMargins(14, 14, 14, 14)
        chat_layout.setSpacing(10)

        chat_heading = QLabel("Conversation")
        chat_heading.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #e8f5ec;"
        )
        chat_layout.addWidget(chat_heading)

        self.ai_chat = QPlainTextEdit()
        self.ai_chat.setObjectName("aiChat")
        self.ai_chat.setReadOnly(True)
        self.ai_chat.setPlaceholderText(
            "Welcome to Ergeffix Soil Analyst.\n\n"
            "Ask about pH, NPK, organic matter, moisture, salinity, "
            "or the results of your latest soil sample."
        )
        self.ai_chat.setMinimumHeight(260)
        chat_layout.addWidget(self.ai_chat, 1)

        prompt_row = QHBoxLayout()
        prompt_row.setSpacing(8)

        quick_question = QPushButton("Explain latest sample")
        quick_question.setObjectName("aiSecondary")
        quick_question.clicked.connect(
            self.ask_ai_about_latest_sample
        )

        clear_button = QPushButton("Clear chat")
        clear_button.setObjectName("aiSecondary")
        clear_button.clicked.connect(self.clear_ai_chat)

        prompt_row.addWidget(quick_question)
        prompt_row.addStretch()
        prompt_row.addWidget(clear_button)

        chat_layout.addLayout(prompt_row)

        self.ai_question = QPlainTextEdit()
        self.ai_question.setObjectName("aiInput")
        self.ai_question.setPlaceholderText(
            "Message Ergeffix Soil Analyst... (Ctrl+Enter to send)"
        )
        self.ai_question.setFixedHeight(85)
        self.ai_question.installEventFilter(self)
        chat_layout.addWidget(self.ai_question)

        send_row = QHBoxLayout()

        privacy_note = QLabel(
            "Your request is sent to Ollama on this computer."
        )
        privacy_note.setObjectName("aiSubtitle")
        privacy_note.setWordWrap(True)

        self.ai_send_button = QPushButton("Send message  ➤")
        self.ai_send_button.setObjectName("aiButton")
        self.ai_send_button.clicked.connect(self.send_ai_message)

        send_row.addWidget(privacy_note, 1)
        send_row.addWidget(self.ai_send_button)

        chat_layout.addLayout(send_row)
        root.addWidget(chat_panel, 1)

        self.ai_worker = None
        return page

    def eventFilter(self, watched, event):
        # Ctrl+Enter sends the message from the AI input box.
        if (
            watched is getattr(self, "ai_question", None)
            and event.type() == event.Type.KeyPress
            and event.key() in (
                Qt.Key.Key_Return,
                Qt.Key.Key_Enter,
            )
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.send_ai_message()
            return True

        return super().eventFilter(watched, event)

    def get_ai_sample_context(self):
        context = {}

        if self.latest_sample_data:
            context["latest_sample"] = self.latest_sample_data

        if self.latest_analysis:
            context["screening_results"] = self.latest_analysis

        return context

    def send_ai_message(self):
        question = self.ai_question.toPlainText().strip()

        if not question:
            self.ai_status.setText("Enter a question first.")
            return

        if self.ai_worker is not None and self.ai_worker.isRunning():
            self.ai_status.setText(
                "Please wait for the current answer to finish."
            )
            return

        self.ai_chat.appendPlainText(
            f"\nYOU\n{question}\n"
            + "─" * 48
        )

        # Include recent chat turns so follow-up questions have context.
        recent_history = self.ai_conversation[-8:]
        contextual_question = question

        if recent_history:
            history_text = "\n".join(
                f"{item['role'].upper()}: {item['content']}"
                for item in recent_history
            )
            contextual_question = (
                "Conversation so far:\n"
                f"{history_text}\n\n"
                "Current user message:\n"
                f"{question}\n\n"
                "Answer the current user message, using the earlier "
                "conversation only where relevant."
            )

        self.ai_conversation.append({
            "role": "user",
            "content": question,
        })

        self.ai_question.clear()
        self.ai_question.setDisabled(True)
        self.ai_send_button.setDisabled(True)
        self.ai_status.setText("● Ergeffix is thinking...")

        self.ai_worker = AIWorker(
            contextual_question,
            self.get_ai_sample_context(),
            self,
        )
        self.ai_worker.response_ready.connect(self.on_ai_response)
        self.ai_worker.error_occurred.connect(self.on_ai_error)
        self.ai_worker.finished.connect(self.on_ai_finished)
        self.ai_worker.start()

    def ask_ai_about_latest_sample(self):
        if self.latest_sample_data is None:
            self.navigate(1)
            self.analysis_status.setText(
                "Enter your measurements and run an analysis first, "
                "then ask the AI about that sample."
            )
            return

        self.navigate(2)
        self.ai_question.setPlainText(
            "Explain my latest soil sample in clear language. "
            "Discuss the pH, nitrogen, phosphorus, potassium, organic "
            "matter, moisture, electrical conductivity, and target crop. "
            "Separate measured values from interpretation, explain "
            "uncertainties, and suggest sensible next steps without "
            "inventing fertilizer quantities."
        )
        self.send_ai_message()

    def on_ai_response(self, answer):
        self.ai_conversation.append({
            "role": "assistant",
            "content": answer,
        })

        self.ai_chat.appendPlainText(
            f"\nERGEFFIX SOIL ANALYST\n{answer}\n"
            + "─" * 48
        )

        self.ai_status.setText("● Response received • Local AI ready")

    def on_ai_error(self, message):
        self.ai_chat.appendPlainText(
            "\nAI CONNECTION ERROR\n"
            f"{message}\n"
            "Check that Ollama is running and that the configured "
            "model name exists.\n"
        )

        self.ai_status.setText(
            "● Request failed • Check Ollama/model configuration"
        )

    def on_ai_finished(self):
        self.ai_question.setDisabled(False)
        self.ai_send_button.setDisabled(False)
        self.ai_question.setFocus()

    def clear_ai_chat(self):
        if self.ai_worker is not None and self.ai_worker.isRunning():
            self.ai_status.setText(
                "Wait for the current answer before clearing the chat."
            )
            return

        self.ai_chat.clear()
        self.ai_conversation.clear()
        self.ai_status.setText("● Conversation cleared")

    # ---------------------------------------------------------
    # PLACEHOLDER PAGES
    # ---------------------------------------------------------

    def create_placeholder(self, title_text, subtitle_text, detail_text):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        card = QFrame()
        card.setObjectName("card")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(14)

        title = QLabel(title_text)
        title.setObjectName("sectionTitle")

        subtitle = QLabel(subtitle_text)
        subtitle.setWordWrap(True)

        detail = QLabel(detail_text)
        detail.setObjectName("muted")
        detail.setWordWrap(True)

        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(detail)

        layout.addWidget(card)
        layout.addStretch()

        return page


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Segoe UI", 10))

    window = SoilMineralApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
