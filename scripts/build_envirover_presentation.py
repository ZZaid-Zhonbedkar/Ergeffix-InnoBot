from __future__ import annotations

import csv
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Ergeffix_Envirover_Presentation.pptx"
LOGO = ROOT / "desktop" / "assets" / "ergeffix-logo-512.png"
ENV_CSV = ROOT / "data" / "simulation" / "environment.csv"
ROBOT_CSV = ROOT / "data" / "simulation" / "robot.csv"

SW, SH = 13.333, 7.5
C = {
    "navy": "18334A",
    "navy2": "254B64",
    "teal": "197A78",
    "teal2": "42AAA0",
    "green": "78A957",
    "lime": "B7D375",
    "gold": "E9B949",
    "coral": "E67E64",
    "cream": "F6F4ED",
    "paper": "FFFEFA",
    "ink": "263C4A",
    "muted": "71828A",
    "line": "DCE4DF",
    "pale_teal": "E6F2EE",
    "pale_blue": "E8F0F5",
    "pale_gold": "FBF2D9",
    "pale_coral": "F9EAE5",
    "white": "FFFFFF",
    "dark": "132532",
}

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
prs.core_properties.title = "Ergeffix Envirover | Environmental Sensing Rover"
prs.core_properties.subject = "Project overview, embedded platform, sensors, software, and simulated data"
prs.core_properties.author = "Ergeffix Project"
prs.core_properties.keywords = "Ergeffix, Envirover, ESP32, environmental sensing, rover"
BLANK = prs.slide_layouts[6]


def rgb(hex_value: str) -> RGBColor:
    return RGBColor.from_string(hex_value)


def rect(slide, x, y, w, h, fill, radius=False, line=None, transparency=0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.fill.transparency = transparency
    sh.line.fill.background() if line is None else None
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(1)
    if radius:
        try:
            sh.adjustments[0] = 0.13
        except (IndexError, TypeError):
            pass
    return sh


def circle(slide, x, y, d, fill, line=None, line_width=1):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(line_width)
    else:
        sh.line.fill.background()
    return sh


def text(slide, value, x, y, w, h, size=16, color=None, bold=False,
         font="Aptos", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
         margin=0, italic=False, fit=True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color or C["ink"])
    if fit:
        pass
    return box


def add_line(slide, x1, y1, x2, y2, color=None, width=1.5, dash=None):
    sh = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    sh.line.color.rgb = rgb(color or C["line"])
    sh.line.width = Pt(width)
    if dash:
        sh.line.dash_style = dash
    return sh


def pill(slide, label, x, y, w, fill, fg=None, size=9):
    rect(slide, x, y, w, 0.31, fill, radius=True)
    text(slide, label.upper(), x + 0.06, y + 0.02, w - 0.12, 0.25,
         size, fg or C["navy"], True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def add_logo(slide, x, y, width):
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(x), Inches(y), width=Inches(width))
    else:
        text(slide, "ERGEFFIX", x, y, width, 0.3, 17, C["teal"], True)


def base_slide(title, kicker, page, dark=False):
    slide = prs.slides.add_slide(BLANK)
    bg = C["navy"] if dark else C["cream"]
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(bg)
    fg = C["white"] if dark else C["navy"]
    subtle = "AFC1C8" if dark else C["muted"]
    text(slide, kicker.upper(), 0.72, 0.42, 8.6, 0.22, 9, C["teal2"] if dark else C["teal"], True)
    text(slide, title, 0.72, 0.78, 11.9, 0.66, 27, fg, True)
    add_line(slide, 0.72, 1.52, 12.62, 1.52, "355368" if dark else C["line"], 1)
    add_logo(slide, 0.72, 6.96, 0.42)
    text(slide, "ERGEFFIX  /  ENVIROVER", 1.2, 7.04, 3.4, 0.2, 8, subtle, True)
    text(slide, f"{page:02d}", 12.05, 6.97, 0.55, 0.28, 10, subtle, True, align=PP_ALIGN.RIGHT)
    return slide


def card(slide, x, y, w, h, title, body, accent=None, fill=None, title_size=14, body_size=11):
    rect(slide, x, y, w, h, fill or C["paper"], radius=True)
    if accent:
        rect(slide, x, y, 0.075, h, accent, radius=True)
    text(slide, title, x + 0.22, y + 0.17, w - 0.4, 0.34, title_size, C["navy"], True)
    text(slide, body, x + 0.22, y + 0.62, w - 0.42, h - 0.75, body_size, C["muted"])


def bullets(slide, items, x, y, w, line_h=0.46, size=13, color=None, dot_color=None):
    for i, item in enumerate(items):
        yy = y + i * line_h
        circle(slide, x, yy + 0.07, 0.1, dot_color or C["teal"])
        text(slide, item, x + 0.22, yy, w - 0.22, line_h - 0.02,
             size, color or C["ink"])


def draw_rover(slide, x, y, scale=1, dark=False):
    """Stylized concept rover illustration (not a photo of a completed chassis)."""
    shell = C["paper"] if dark else C["navy"]
    wheel = C["dark"] if dark else C["navy2"]
    glass = C["teal2"]
    # wheels and fenders
    for wx in (x + 0.35 * scale, x + 3.05 * scale):
        rect(slide, wx, y + 1.15 * scale, 0.48 * scale, 1.2 * scale, wheel, radius=True)
        for wy in (y + 1.32 * scale, y + 1.82 * scale):
            circle(slide, wx + 0.13 * scale, wy, 0.2 * scale, "5B7887")
    # body / deck
    rect(slide, x + 0.48 * scale, y + 0.85 * scale, 2.95 * scale, 1.58 * scale,
         shell, radius=True)
    rect(slide, x + 0.7 * scale, y + 0.65 * scale, 2.5 * scale, 0.38 * scale,
         C["teal"] if dark else C["teal2"], radius=True)
    # front sensor bar
    rect(slide, x + 3.04 * scale, y + 1.19 * scale, 0.6 * scale, 0.78 * scale, C["gold"], radius=True)
    circle(slide, x + 3.16 * scale, y + 1.38 * scale, 0.18 * scale, C["paper"])
    circle(slide, x + 3.16 * scale, y + 1.65 * scale, 0.18 * scale, C["paper"])
    # sensor mast and camera
    rect(slide, x + 1.8 * scale, y + 0.07 * scale, 0.14 * scale, 0.64 * scale, C["gold"], radius=True)
    rect(slide, x + 1.48 * scale, y - 0.06 * scale, 0.78 * scale, 0.38 * scale,
         C["navy2"], radius=True)
    circle(slide, x + 1.72 * scale, y + 0.015 * scale, 0.22 * scale, C["teal2"])
    # three line sensors underneath
    for sx in (x + 1.4 * scale, x + 1.82 * scale, x + 2.24 * scale):
        circle(slide, sx, y + 2.34 * scale, 0.22 * scale, C["coral"])
    text(slide, "CONCEPT ROVER • NOT TO SCALE", x + 0.45 * scale, y + 2.62 * scale,
         3.2 * scale, 0.25 * scale, max(7, int(8 * scale)),
         C["muted"] if not dark else "B8C9CD", True, align=PP_ALIGN.CENTER)


def data_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def chart_card(slide, x, y, w, h, title, subtitle, points, y_min, y_max, color,
               unit="", labels=None, fill=None):
    rect(slide, x, y, w, h, fill or C["paper"], radius=True)
    text(slide, title, x + 0.2, y + 0.16, w - 0.4, 0.3, 13, C["navy"], True)
    text(slide, subtitle, x + 0.2, y + 0.48, w - 0.4, 0.28, 9, C["muted"])
    gx, gy = x + 0.55, y + 1.0
    gw, gh = w - 0.85, h - 1.55
    # horizontal grid, labels, and axes
    for i in range(4):
        yy = gy + gh * i / 3
        add_line(slide, gx, yy, gx + gw, yy, C["line"], 0.7)
        val = y_max - (y_max - y_min) * i / 3
        text(slide, f"{val:.0f}{unit}", x + 0.08, yy - 0.1, 0.4, 0.2, 8, C["muted"], align=PP_ALIGN.RIGHT)
    n = len(points)
    if n > 1:
        coords = [
            (gx + gw * i / (n - 1), gy + gh * (1 - (v - y_min) / (y_max - y_min)))
            for i, v in enumerate(points)
        ]
        for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
            add_line(slide, x1, y1, x2, y2, color, 1.8)
        for i in range(0, n, max(1, n // 9)):
            px, py = coords[i]
            circle(slide, px - 0.035, py - 0.035, 0.07, color)
    if labels:
        text(slide, labels[0], gx, gy + gh + 0.1, 0.75, 0.2, 8, C["muted"])
        text(slide, labels[1], gx + gw - 0.75, gy + gh + 0.1, 0.75, 0.2, 8, C["muted"], align=PP_ALIGN.RIGHT)


def component_row(slide, y, name, pin, purpose, icon_color):
    circle(slide, 0.95, y + 0.03, 0.34, icon_color)
    text(slide, name, 1.45, y, 2.8, 0.31, 12, C["navy"], True)
    pill(slide, pin, 4.25, y + 0.01, 1.0, C["pale_blue"], C["navy"], 8)
    text(slide, purpose, 5.45, y, 6.8, 0.39, 11, C["muted"])


# Read the repository's explicitly marked simulation files. These are never labeled as field data.
env = data_rows(ENV_CSV)
robot = data_rows(ROBOT_CSV)
temps = [float(r["temperature_c"]) for r in env if r.get("temperature_c") not in (None, "")]
hums = [float(r["humidity_percent"]) for r in env if r.get("humidity_percent") not in (None, "")]
ldrs = [float(r["ldr_adc_percent"]) for r in env if r.get("ldr_adc_percent") not in (None, "")]
dists = [float(r["distance_cm"]) for r in robot if r.get("distance_cm") not in (None, "")]
state_counts = {s: sum(1 for r in robot if r.get("obstacle_state") == s)
                for s in ("CLEAR", "CAUTION", "TOO_CLOSE", "INVALID")}

# 01 — Cover
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = rgb(C["navy"])
rect(s, 0, 0, 0.18, SH, C["teal2"])
add_logo(s, 0.75, 0.55, 1.2)
pill(s, "PROJECT SHOWCASE", 0.76, 2.18, 3.1, "294C5D", C["lime"], 8)
text(s, "ENVIROVER", 0.76, 2.72, 5.9, 0.82, 40, C["white"], True)
text(s, "A mobile environmental sensing car", 0.8, 3.63, 5.5, 0.55, 21, C["lime"], True)
text(s, "Sense the space. Log the signal. Move with care.", 0.8, 4.36, 4.8, 0.7, 16, "D0DDE0")
text(s, "ESP32  •  SENSOR ARRAY  •  LOCAL DATA  •  READ-ONLY AI PROFILE", 0.8, 5.75, 5.5, 0.28, 9, "B8C9CD", True)
draw_rover(s, 7.42, 2.15, 1.18, dark=True)
text(s, "ERGEFFIX", 0.8, 6.85, 2.0, 0.28, 12, C["teal2"], True)
text(s, "Engineering concept • Hardware calibration and field validation remain in progress",
     3.0, 6.85, 9.3, 0.3, 9, "B8C9CD", italic=True, align=PP_ALIGN.RIGHT)

# 02 — Vision
s = base_slide("A rover built to make spaces measurable", "01 / THE IDEA", 2)
text(s, "Envirover is the car-shaped edge of a wider sensing workflow: gather local readings, attach context, and make the result understandable.",
     0.82, 1.82, 7.25, 0.85, 19, C["navy"], True)
card(s, 0.82, 3.0, 3.72, 2.45, "01  MOVE", "A differential-drive platform supports direct manual steering and a simple line-follow mode.", C["teal"], title_size=15, body_size=13)
card(s, 4.8, 3.0, 3.72, 2.45, "02  MEASURE", "Environmental and proximity sensors provide readings that can be timestamped and logged.", C["gold"], title_size=15, body_size=13)
card(s, 8.78, 3.0, 3.72, 2.45, "03  EXPLAIN", "A local dashboard and optional analysis tools help people inspect data without taking control away from safety logic.", C["green"], title_size=15, body_size=13)
pill(s, "DESIGN INTENT", 0.9, 5.83, 1.45, C["pale_teal"], C["teal"], 8)
text(s, "Useful readings first; autonomy claims only after the hardware proves them.",
     2.55, 5.83, 8.9, 0.3, 12, C["muted"], italic=True)

# 03 — The vehicle
s = base_slide("Meet the Envirover platform", "02 / THE CAR", 3)
rect(s, 0.82, 1.84, 5.15, 4.55, C["navy"], radius=True)
draw_rover(s, 1.5, 2.62, 1.08, dark=True)
text(s, "Chassis concept illustration • not a photograph", 1.15, 5.95, 4.45, 0.22, 9, "C5D2D4", italic=True, align=PP_ALIGN.CENTER)
card(s, 6.4, 1.95, 2.8, 1.8, "CONTROL CORE", "ESP32 development board is the single motion and robot-sensor controller.", C["teal"], body_size=11)
card(s, 9.45, 1.95, 2.8, 1.8, "DRIVE", "Two motor channels through an L298N-style dual H-bridge mapping.", C["coral"], body_size=11)
card(s, 6.4, 4.05, 2.8, 1.8, "SENSE", "Three line inputs, front distance sensing, plus temperature, humidity and light.", C["gold"], body_size=11)
card(s, 9.45, 4.05, 2.8, 1.8, "RECORD", "Local Wi-Fi dashboard and optional SD CSV logging on the vehicle.", C["green"], body_size=11)

# 04 — Architecture
s = base_slide("One controller on the car. A clear path for the data.", "03 / SYSTEM ARCHITECTURE", 4)
# flow cards
boxes = [
    (0.82, "SENSORS + DRIVE", "DHT22 • LDR • 3× line\nHC-SR04 • motors", C["pale_teal"], C["teal"]),
    (3.95, "ESP32 ON-BOARD", "Control loop • safety\nHTTP • SD CSV", C["pale_blue"], C["navy2"]),
    (7.08, "LOCAL SERVICES", "Rust/Axum • SQLite\nDashboard • capture API", C["pale_gold"], C["gold"]),
    (10.2, "ANALYSIS", "Python tools • Ollama\nRead-only summaries", C["pale_coral"], C["coral"]),
]
for x, title, body, fill, accent in boxes:
    rect(s, x, 2.28, 2.3, 1.55, fill, radius=True)
    text(s, title, x + 0.16, 2.52, 1.98, 0.26, 10, accent, True, align=PP_ALIGN.CENTER)
    text(s, body, x + 0.14, 2.98, 2.02, 0.62, 11, C["ink"], align=PP_ALIGN.CENTER)
for x in (3.18, 6.31, 9.44):
    add_line(s, x, 3.05, x + 0.57, 3.05, C["teal"], 2.1)
    circle(s, x + 0.49, 2.97, 0.16, C["teal"])
text(s, "The ESP32 serves its own access-point dashboard; the backend is a separate host process.",
     0.92, 4.26, 11.45, 0.42, 14, C["navy"], True, align=PP_ALIGN.CENTER)
rect(s, 1.08, 5.0, 11.18, 0.84, C["paper"], radius=True)
text(s, "OPTIONAL CAMERA", 1.34, 5.18, 1.65, 0.25, 10, C["teal"], True)
text(s, "ESP32-CAM or phone / IP camera → JPEG + capture metadata → backend storage and review.",
     3.12, 5.16, 8.68, 0.34, 12, C["muted"])
pill(s, "SEPARATE MODULE", 1.35, 5.96, 1.45, C["pale_blue"], C["navy2"], 8)
text(s, "Camera is optional and its first-time programming / power requirements are separate from the main rover ESP32.",
     2.98, 5.96, 8.8, 0.35, 10, C["muted"], italic=True)

# 05 — Motion hardware and pins
s = base_slide("Motion stack: the parts that make it roll", "04 / HARDWARE", 5)
rect(s, 0.82, 1.82, 5.5, 4.78, C["paper"], radius=True)
text(s, "MOTION + NAVIGATION COMPONENTS", 1.08, 2.06, 4.9, 0.27, 11, C["teal"], True)
component_row(s, 2.58, "ESP32 dev board", "CORE", "Runs drive control, web UI, sensor reads and safety checks.", C["teal"])
component_row(s, 3.2, "L298N dual H-bridge", "DRIVER", "Receives PWM and direction signals; motors need their own supply.", C["gold"])
component_row(s, 3.82, "Left / right DC motors", "2 CH", "Differential steering: forward, reverse, pivot left/right.", C["coral"])
component_row(s, 4.44, "IR line sensor array", "3 INPUTS", "Left / centre / right analog values guide line corrections.", C["green"])
component_row(s, 5.06, "HC-SR04 ultrasonic", "RANGE", "Front distance input; invalid or close readings stop motion.", C["navy2"])
text(s, "PIN MAP  •  DRIVE", 6.78, 1.98, 2.6, 0.25, 11, C["teal"], True)
# compact pin mapping matrix
pin_data = [
    ("Left PWM / IN1 / IN2", "25 / 26 / 27"),
    ("Right PWM / IN1 / IN2", "32 / 33 / 14"),
    ("Line L / C / R", "36 / 39 / 35"),
    ("Ultrasonic TRIG / ECHO", "22 / 21"),
]
for i, (name, pin) in enumerate(pin_data):
    yy = 2.44 + i * 0.73
    rect(s, 6.75, yy, 5.42, 0.58, C["pale_blue"] if i % 2 == 0 else C["paper"], radius=True)
    text(s, name, 6.95, yy + 0.13, 3.15, 0.25, 10, C["ink"], True)
    text(s, pin, 10.2, yy + 0.13, 1.7, 0.25, 10, C["teal"], True, align=PP_ALIGN.RIGHT)
rect(s, 6.75, 5.72, 5.42, 0.75, C["pale_gold"], radius=True)
text(s, "Electrical note", 6.95, 5.86, 1.5, 0.24, 10, C["navy"], True)
text(s, "HC-SR04 echo is 5 V: divide / level-shift before ESP32 GPIO21.",
     8.42, 5.82, 3.48, 0.48, 10, C["muted"])

# 06 — environmental and storage hardware
s = base_slide("Measure the environment; keep a trace", "05 / HARDWARE", 6)
component_row(s, 1.95, "DHT22", "GPIO 15", "Temperature + relative humidity; sample interval is 2.5 seconds.", C["coral"])
component_row(s, 2.72, "LDR voltage divider", "GPIO 34", "12-bit ADC reading normalized to %; relative light proxy, not calibrated lux.", C["gold"])
component_row(s, 3.49, "MicroSD SPI module", "5 / 18 / 19 / 23", "CS / SCK / MISO / MOSI; stores environment.csv and robot.csv.", C["teal"])
component_row(s, 4.26, "Optional camera", "SEPARATE", "ESP32-CAM firmware supports capture, MJPEG stream and backend upload.", C["green"])
rect(s, 0.88, 5.18, 11.43, 0.96, C["navy"], radius=True)
text(s, "ENVIRONMENT LOG", 1.12, 5.44, 1.8, 0.22, 10, C["lime"], True)
text(s, "timestamp • DHT validity • °C • %RH • raw LDR • ADC %", 3.05, 5.4, 4.15, 0.3, 11, C["white"], True)
text(s, "ROBOT LOG", 7.56, 5.44, 1.2, 0.22, 10, C["gold"], True)
text(s, "line values • distance • obstacle state • motion state", 8.82, 5.34, 3.15, 0.44, 10, "D0DDE0")
text(s, "Shared ground required. Sensor outputs connected to ESP32 must stay within 3.3 V limits.",
     1.1, 6.36, 10.9, 0.25, 10, C["muted"], italic=True, align=PP_ALIGN.CENTER)

# 07 — Software features
s = base_slide("Designed for hands-on control and understandable feedback", "06 / FEATURES", 7)
feature_data = [
    (0.85, 1.95, "REMOTE DRIVE", "Hold Forward / Back / Left / Right from the ESP32 dashboard; release to stop.", C["teal"], "01"),
    (4.78, 1.95, "LINE FOLLOW", "Three-channel line pattern logic adjusts left/right PWM; lost or ambiguous line stops.", C["green"], "02"),
    (8.72, 1.95, "OBSTACLE GUARD", "Distance checked about every 100 ms; invalid readings stop the rover.", C["coral"], "03"),
    (0.85, 4.1, "COMMAND TIMEOUT", "Manual drive is refreshed while held; no refresh for 450 ms triggers stop.", C["gold"], "04"),
    (4.78, 4.1, "LOCAL DASHBOARD", "Status, environment, telemetry and CSV downloads over ESP32 Wi-Fi AP.", C["navy2"], "05"),
    (8.72, 4.1, "READ-ONLY AI", "Qwen3 8B text + LLaVA 7B vision profiles; Ollama runtime not yet verified. No motor control.", C["teal2"], "06"),
]
for x, y, title, body, accent, num in feature_data:
    rect(s, x, y, 3.66, 1.74, C["paper"], radius=True)
    circle(s, x + 0.22, y + 0.2, 0.38, accent)
    text(s, num, x + 0.22, y + 0.27, 0.38, 0.18, 9, C["white"], True, align=PP_ALIGN.CENTER)
    text(s, title, x + 0.74, y + 0.22, 2.62, 0.29, 12, C["navy"], True)
    text(s, body, x + 0.24, y + 0.75, 3.14, 0.72, 11, C["muted"])
pill(s, "CALIBRATION STILL REQUIRED", 4.98, 6.2, 2.3, C["pale_gold"], C["navy"], 8)
text(s, "Line polarity, threshold and motor polarity must be checked on the actual chassis.",
     7.45, 6.22, 4.6, 0.27, 10, C["muted"], italic=True)

# 08 — Data / software
s = base_slide("From pin-level signal to a human-readable report", "07 / SOFTWARE", 8)
# Four layer tracks
layers = [
    ("EMBEDDED", "PlatformIO • Arduino framework • C++", "ESP32 firmware • AP dashboard • ADC / GPIO • SPI SD", C["teal"]),
    ("DATA SERVICE", "Rust • Axum • SQLite", "Port 8780 • camera upload • sensor ingestion • review endpoints", C["gold"]),
    ("ANALYSIS", "Python • Requests • Ollama", "Read-only API fetch • local language model • JSON report", C["coral"]),
    ("EXPLORATION", "Notebooks • desktop UI", "CSV preprocessing • camera-zone analysis • interactive views", C["green"]),
]
for i, (label, stack, role, accent) in enumerate(layers):
    yy = 1.92 + i * 1.06
    rect(s, 0.98, yy, 2.0, 0.74, accent, radius=True)
    text(s, label, 1.09, yy + 0.19, 1.78, 0.23, 10, C["white"], True, align=PP_ALIGN.CENTER)
    rect(s, 3.24, yy, 8.92, 0.74, C["paper"], radius=True)
    text(s, stack, 3.52, yy + 0.1, 3.7, 0.25, 12, C["navy"], True)
    text(s, role, 7.18, yy + 0.12, 4.62, 0.42, 10, C["muted"])
    if i < 3:
        add_line(s, 1.98, yy + 0.77, 1.98, yy + 1.03, C["line"], 1.4)
rect(s, 1.0, 6.35, 11.15, 0.42, C["pale_teal"], radius=True)
text(s, "Principle: source and quality labels travel with the data; AI analysis does not issue control commands.",
     1.18, 6.44, 10.8, 0.2, 10, C["teal"], True, align=PP_ALIGN.CENTER)

# 09 — Environmental simulation chart
s = base_slide("Example environmental traces", "08 / DATA STORY  •  SIMULATION", 9)
pill(s, "SIMULATED DATA ONLY", 9.87, 0.42, 2.05, C["pale_gold"], C["navy"], 8)
# sample down to about 26 points for legible chart shapes

def downsample(vals, count=28):
    if len(vals) <= count:
        return vals
    return [vals[round(i * (len(vals) - 1) / (count - 1))] for i in range(count)]

chart_card(s, 0.82, 1.86, 5.72, 3.83, "Temperature", "Recorded simulation samples • °C", downsample(temps),
           min(20, min(temps) - 1), max(30, max(temps) + 1), C["coral"], "°", ("start", "end"))
chart_card(s, 6.78, 1.86, 5.72, 3.83, "Relative humidity", "Recorded simulation samples • %RH", downsample(hums),
           0, 100, C["teal"], "%", ("start", "end"))
# KPI strip
metrics = [
    (str(len(env)), "environment records"),
    (f"{sum(temps)/len(temps):.1f} °C", "mean temperature"),
    (f"{sum(hums)/len(hums):.1f}%", "mean relative humidity"),
]
for i, (value, label) in enumerate(metrics):
    xx = 1.02 + i * 3.76
    text(s, value, xx, 5.92, 2.6, 0.37, 19, C["navy"], True, align=PP_ALIGN.CENTER)
    text(s, label, xx, 6.3, 2.6, 0.22, 9, C["muted"], align=PP_ALIGN.CENTER)
text(s, "Illustrative records generated by tests/simulate_robot.py; not evidence of physical-car performance.",
     1.12, 6.63, 10.9, 0.18, 8, C["coral"], True, align=PP_ALIGN.CENTER)

# 10 — Light and proximity simulation
s = base_slide("Light and distance turn readings into context", "09 / DATA STORY  •  SIMULATION", 10)
pill(s, "SIMULATED DATA ONLY", 9.87, 0.42, 2.05, C["pale_gold"], C["navy"], 8)
chart_card(s, 0.82, 1.86, 5.72, 3.83, "Relative light proxy", "LDR ADC normalized to 0–100% • not lux", downsample(ldrs),
           0, 100, C["gold"], "%", ("start", "end"))
chart_card(s, 6.78, 1.86, 5.72, 3.83, "Front distance", "HC-SR04 simulation samples • cm", downsample(dists),
           0, max(110, max(dists) + 5), C["navy2"], " cm", ("start", "end"))
text(s, "LDR range", 1.05, 5.94, 1.25, 0.21, 10, C["muted"], True)
text(s, f"{min(ldrs):.1f}–{max(ldrs):.1f}% ADC", 2.45, 5.87, 2.5, 0.36, 18, C["navy"], True)
text(s, "Distance range", 6.98, 5.94, 1.55, 0.21, 10, C["muted"], True)
text(s, f"{min(dists):.1f}–{max(dists):.1f} cm", 8.65, 5.87, 2.6, 0.36, 18, C["navy"], True)
text(s, "An ADC percentage is a relative signal, not a calibrated lux reading. Obstacle counts are shown on the next slide.",
     1.0, 6.4, 11.3, 0.26, 9, C["muted"], italic=True, align=PP_ALIGN.CENTER)

# 11 — obstacle state chart
s = base_slide("Safety telemetry is visible—not a performance claim", "10 / DATA STORY  •  SIMULATION", 11)
pill(s, f"{len(robot)} SIMULATED ROBOT ROWS", 9.48, 0.42, 2.45, C["pale_gold"], C["navy"], 8)
text(s, "Obstacle-state distribution", 0.98, 1.92, 5.3, 0.34, 16, C["navy"], True)
text(s, "Count of labelled simulation rows", 0.98, 2.3, 5.2, 0.24, 10, C["muted"])
bar_items = [("CLEAR", state_counts["CLEAR"], C["green"]),
             ("CAUTION", state_counts["CAUTION"], C["gold"]),
             ("TOO CLOSE", state_counts["TOO_CLOSE"], C["coral"])]
for i, (label, value, color) in enumerate(bar_items):
    yy = 2.9 + i * 0.9
    text(s, label, 1.0, yy, 1.45, 0.25, 10, C["navy"], True)
    rect(s, 2.55, yy - 0.02, 3.2, 0.3, C["line"], radius=True)
    rect(s, 2.55, yy - 0.02, 3.2 * value / max(v for _, v, _ in bar_items), 0.3, color, radius=True)
    text(s, f"{value}  ({value/len(robot)*100:.0f}%)", 5.9, yy - 0.03, 1.35, 0.3, 11, C["navy"], True)
rect(s, 7.65, 1.95, 4.55, 3.55, C["pale_gold"], radius=True)
text(s, "Interpretation guardrail", 7.98, 2.27, 3.9, 0.35, 15, C["navy"], True)
bullets(s, [
    "These are generated scenario labels, not observed obstacle encounters.",
    "The simulation log has no rows marked motor_moving.",
    "The values cannot certify stopping distance or field safety.",
], 8.0, 2.93, 3.78, line_h=0.67, size=11, dot_color=C["coral"])
text(s, "Physical validation must check sensor thresholds, invalid echoes, motor cut-off and repeatable braking with the chassis lifted first.",
     1.0, 5.92, 11.2, 0.46, 11, C["muted"], italic=True, align=PP_ALIGN.CENTER)

# 12 — Operation / user workflow
s = base_slide("A simple field workflow keeps the operator in the loop", "11 / HOW TO USE", 12)
steps = [
    ("01", "POWER + CHECK", "Stable ESP32 supply; separate motor power; common ground; verify sensor wiring."),
    ("02", "CONNECT", "Join Wi-Fi AP Ergeffix-Robot and open the local dashboard at 192.168.4.1."),
    ("03", "INSPECT", "Check sensor values and SD status; validate line threshold and obstacle readings."),
    ("04", "TEST", "With wheels lifted, test each direction; then try line mode on a marked short track."),
    ("05", "REVIEW", "Download CSV logs or inspect capture/sensor records in the separate backend."),
]
for i, (num, title, body) in enumerate(steps):
    yy = 1.9 + i * 0.89
    circle(s, 0.98, yy + 0.05, 0.42, C["teal"] if i < 3 else C["gold"])
    text(s, num, 0.98, yy + 0.15, 0.42, 0.18, 9, C["white"], True, align=PP_ALIGN.CENTER)
    text(s, title, 1.62, yy + 0.01, 2.1, 0.28, 12, C["navy"], True)
    text(s, body, 3.75, yy, 6.7, 0.53, 11, C["muted"])
    if i < len(steps) - 1:
        add_line(s, 1.19, yy + 0.5, 1.19, yy + 0.86, C["line"], 1.6)
rect(s, 10.65, 2.22, 1.54, 2.85, C["navy"], radius=True)
text(s, "STOP", 10.9, 2.55, 1.05, 0.46, 19, C["white"], True, align=PP_ALIGN.CENTER)
text(s, "Keep the physical stop / power cut accessible during tests.", 10.84, 3.3, 1.15, 1.18, 11, "D0DDE0", align=PP_ALIGN.CENTER)

# 13 — status and next milestones
s = base_slide("What is implemented—and what still needs proving", "12 / READINESS", 13)
card(s, 0.88, 1.95, 3.7, 3.65, "IN THE REPOSITORY", "ESP32 AP dashboard + REST endpoints\n\nManual / line modes\n\nDHT22 + LDR + line + ultrasonic\n\nSD CSV logging\n\nRust capture / sensor APIs\n\nRead-only Qwen3 8B text + LLaVA 7B vision profiles; runtime unverified", C["teal"], body_size=12)
card(s, 4.82, 1.95, 3.7, 3.65, "CALIBRATE ON HARDWARE", "Line-sensor polarity and 12-bit threshold\n\nMotor polarity and PWM response\n\nUltrasonic echo level shifting\n\nPower integrity under motor load\n\nSD card / DHT wiring and sample health", C["gold"], body_size=12)
card(s, 8.75, 1.95, 3.7, 3.65, "VALIDATE BEFORE FIELD USE", "Wheel-lift direction test\n\nEmergency stop and timeout\n\nObstacle-stop repeatability\n\nLine-loss stop behavior\n\nShort, supervised low-speed track\n\nCamera power / initial flash separately", C["coral"], body_size=12)
text(s, "Repository status notes say sensor calibration and physical robot navigation have not yet been run.",
     1.05, 6.05, 11.15, 0.32, 11, C["navy"], True, align=PP_ALIGN.CENTER)

# 14 — Closing
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = rgb(C["navy"])
add_logo(s, 0.78, 0.62, 0.88)
text(s, "THE ENVIROVER", 0.82, 1.78, 5.2, 0.62, 30, C["white"], True)
text(s, "A small rover. A richer picture of the space around it.",
     0.85, 2.63, 5.2, 0.78, 21, C["lime"], True)
text(s, "Measure locally. Move deliberately. Learn from the data.",
     0.86, 3.68, 5.0, 0.62, 15, "D0DDE0")
draw_rover(s, 7.38, 2.04, 1.2, dark=True)
text(s, "ERGEFFIX  •  ENVIROVER", 0.86, 6.54, 3.8, 0.28, 10, C["teal2"], True)
text(s, "Project overview • Ergeffix", 8.3, 6.54, 3.9, 0.28, 9, "B8C9CD", align=PP_ALIGN.RIGHT)

prs.save(OUT)
print(f"Wrote {OUT}")
print(f"Slides: {len(prs.slides)}")
