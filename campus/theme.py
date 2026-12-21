"""Native widgets and original vector artwork. No browser surface."""

from math import cos, pi, sin
from pathlib import Path
from random import Random

from PySide6.QtCore import QPointF as P
from PySide6.QtCore import QRectF as R
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

INK = "#f4f0e5"
GOLD = "#efc988"
MUTED = "#adbac6"
MINT = "#8ad9c3"
PANEL = "#172332"
DIM = "#8496a8"

STYLE = """
QWidget {color:#f4f0e5; background:transparent; outline:0;}
QMainWindow, QDialog, QMessageBox, QWidget#page {background:#0e1723;}
QWidget#side { background:#101b29; border-right:1px solid #263343; }
QFrame#panel {background:#172332;border:1px solid #2b394a;border-radius:17px;}
QFrame#rule {background:#2c3b4b;max-height:1px;min-height:1px;}
QFrame#tag {background:#213039;border-radius:8px;}
QPushButton {border:1px solid #3a495a;background:#1c2939;border-radius:9px;color:#e9eef2;padding:10px 15px;text-align:center;}
QPushButton:hover {border-color:#caa974;background:#283747;}
QPushButton:pressed {background:#324252;}
QPushButton#gold {background:#efc988;border:1px solid #efc988;color:#16202b;font-weight:600;}
QPushButton#gold:hover {background:#ffdc9e;}
QPushButton#nav {padding:13px 12px;text-align:left;background:transparent;color:#b8c4d2;border:1px solid transparent;}
QPushButton#nav:checked {color:#f6d79f;background:#2d3033;border-color:#584d3f;}
QPushButton#nav:hover {background:#203044;}
QPushButton#link {padding:7px 2px;background:transparent;color:#efc988;text-align:left;border:1px solid transparent;}
QPushButton#link:hover {color:#ffebc4;}
QPushButton:disabled {background:#1a2633;color:#89929e;border:1px solid #34404a;}
QLineEdit,QPlainTextEdit,QComboBox,QDateEdit,QTimeEdit,QSpinBox {background:#101b29;color:#eef1f3;border:1px solid #3a4b5f;border-radius:8px;padding:9px 10px;selection-background-color:#37597a;}
QComboBox QAbstractItemView, QAbstractItemView {color:#f2f2f2;background:#182535;selection-background-color:#39475a;border:1px solid #445669;min-width:150px;padding:4px;}
QAbstractItemView::item {padding:6px;}
QPushButton:focus,QPushButton#nav:focus,QPushButton#link:focus,QPushButton#gold:focus,QLineEdit:focus,QComboBox:focus,QPlainTextEdit:focus,QSpinBox:focus,QDateEdit:focus,QTimeEdit:focus {border:1px solid #88d9c7;}
QRadioButton {padding:11px 13px;background:#101b29;border:1px solid #304052;border-radius:9px;spacing:10px;}
QRadioButton:checked {border-color:#e5be84;color:#f7d795;}
QRadioButton:focus {border-color:#88d9c7;}
QScrollArea {border:0px;}
QScrollBar:vertical {background:#101926;width:8px;margin:0px;}
QScrollBar::handle:vertical {background:#3f5063;min-height:32px;border-radius:4px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QCalendarWidget QWidget {background:#1b293a;}
QCalendarWidget QToolButton {background:#223346; padding:8px;}
QToolTip {background:#1b293c;color:#fff1df;border:1px solid #4f6177;padding:6px;}
"""


def font(px=14, kind="Inter", strong=False, italic=False):
    f = QFont(kind)
    f.setPixelSize(px)
    f.setItalic(italic)
    if strong:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def setup(app):
    app.setStyle("Fusion")
    for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))
    app.setFont(font())
    app.setStyleSheet(STYLE)
    app.setWindowIcon(symbol("logo", GOLD, 64))


def text(
    value,
    size=14,
    color=INK,
    *,
    strong=False,
    serif=False,
    mono=False,
    italic=False,
    wrap=False,
):
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(str(value))
    label.setWordWrap(wrap)
    label.setFont(
        font(
            size,
            "Instrument Serif" if serif else "IBM Plex Mono" if mono else "Inter",
            strong,
            italic,
        )
    )
    label.setStyleSheet("color:" + color + ";")
    if wrap:
        label.setMinimumWidth(1)
        label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return label


def title(value, size=34, color=INK):
    return text(value, size, color, serif=True)


def eyebrow(value, color=GOLD):
    t = text(value.upper(), 11, color, mono=True)
    f = t.font()
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.3)
    t.setFont(f)
    return t


def btn(value, fn=None, kind="", key=""):
    b = QPushButton(value)
    b.setObjectName(kind)
    b.setProperty("key", key or value)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setAutoDefault(False)
    if fn is not None:
        b.clicked.connect(lambda _checked=False: fn())
    return b


def field(hint, limit=80):
    item = QLineEdit()
    item.setPlaceholderText(hint)
    item.setAccessibleName(hint)
    item.setMaxLength(limit)
    return item


def combo(items, name, index=0):
    c = QComboBox()
    c.setAccessibleName(name)
    c.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
    )
    c.setMinimumContentsLength(9)
    c.setMinimumWidth(110)
    for item in items:
        if isinstance(item, tuple):
            c.addItem(item[0], item[1])
        else:
            c.addItem(item, item)
    c.setCurrentIndex(index)
    return c


def box(vertical=True, space=10, pad=0, kind=""):
    item = QFrame()
    item.setObjectName(kind)
    layout = (QVBoxLayout if vertical else QHBoxLayout)(item)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(space)
    return item


def panel(space=12, pad=22):
    return box(True, space, pad, "panel")


def fill(item, *children):
    for child in children:
        if child is None:
            item.layout().addStretch(1)
        elif isinstance(child, int):
            item.layout().addSpacing(child)
        elif isinstance(child, tuple):
            item.layout().addWidget(*child)
        else:
            item.layout().addWidget(child)
    return item


def row(*children, space=10):
    return fill(box(False, space), *children)


def column(*children, space=7):
    return fill(box(True, space), *children)


def rule():
    r = QFrame()
    r.setObjectName("rule")
    return r


def symbol(name, color=MUTED, size=22):
    canvas = QPixmap(size * 3, size * 3)
    canvas.fill(Qt.GlobalColor.transparent)
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 8, size / 8)
    p.setPen(
        QPen(
            QColor(color),
            1.45,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )

    def line(*points):
        for a, b in zip(points, points[1:]):
            p.drawLine(P(*a), P(*b))

    if name in ("logo", "Practice"):
        line(
            (2, 6),
            (8, 7),
            (12, 10),
            (16, 7),
            (22, 6),
            (22, 18),
            (16, 19),
            (12, 22),
            (8, 19),
            (2, 18),
            (2, 6),
        )
        line((12, 10), (12, 22))
        if name == "logo":
            p.setBrush(QColor(color))
            line((12, 1), (12, 6))
            line((9.5, 3.5), (14.5, 3.5))
    elif name == "Today":
        for x in (3, 13.5):
            for y in (3, 13.5):
                p.drawRoundedRect(R(x, y, 7.5, 7.5), 1.5, 1.5)
    elif name == "Timetable":
        p.drawRoundedRect(R(3, 5, 18, 16), 2, 2)
        line((4, 10), (20, 10))
        for x in (8, 16):
            line((x, 3), (x, 7))
        line((7, 14), (9, 14))
        line((13, 14), (17, 14))
    elif name == "Coursework":
        p.drawRoundedRect(R(4, 3, 16, 18), 2, 2)
        line((8, 9), (16, 9))
        line((8, 15), (10, 17), (16, 12))
    elif name == "AI Tutor":
        line(
            (11, 3),
            (13, 10),
            (20, 12),
            (13, 14),
            (11, 21),
            (9, 14),
            (2, 12),
            (9, 10),
            (11, 3),
        )
        line((19, 2), (19, 7))
        line((16.5, 4.5), (21.5, 4.5))
    elif name == "Classroom":
        p.drawEllipse(P(10, 7), 4, 4)
        p.drawArc(R(3, 14, 14, 12), 0, 180 * 16)
        p.drawArc(R(13, 4, 8, 8), -75 * 16, 145 * 16)
        p.drawArc(R(11, 14, 11, 12), 0, 70 * 16)
    else:
        line((3, 3), (3, 21), (21, 21))
        for x, y in [(8, 14), (13, 6), (18, 10)]:
            line((x, 17), (x, y))
    p.end()
    canvas.setDevicePixelRatio(3)
    return QIcon(canvas)


class Sky(QFrame):
    """A small armillary sphere above a terraced college observatory."""

    def __init__(self, animate=True):
        super().__init__()
        self.setMinimumHeight(258)
        self.setLayout(QVBoxLayout())
        self.layout().setContentsMargins(30, 25, 25, 25)
        self.layout().setSpacing(5)
        self.phase = 0.0
        self.animate = animate
        self.clock = QTimer(self, interval=65)
        self.clock.timeout.connect(self.step)

    def step(self):
        self.phase += 0.012
        self.update()

    def showEvent(self, event):
        if self.animate:
            self.clock.start()

    def hideEvent(self, event):
        self.clock.stop()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        border = R(1, 1, w - 2, h - 2)
        path = QPainterPath()
        path.addRoundedRect(border, 20, 20)
        p.setClipPath(path)
        bg = QLinearGradient(0, 0, w, h)
        for x, c in [
            (0, "#213348"),
            (0.47, "#192b42"),
            (0.83, "#1c334a"),
            (1, "#4a4145"),
        ]:
            bg.setColorAt(x, QColor(c))
        p.fillPath(path, bg)
        p.save()
        cx = w * 0.765
        scale = min(w / 950, h / 260)
        p.translate(cx, h * 0.50)
        p.scale(scale, scale)
        glow = QRadialGradient(0, 64, 236)
        glow.setColorAt(0, QColor(246, 189, 103, 92))
        glow.setColorAt(1, QColor(234, 159, 102, 0))
        p.fillRect(R(-260, -180, 520, 390), glow)
        rng = Random(65)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(164):
            x, y = rng.uniform(-320, 320), rng.uniform(-170, 86)
            r = rng.uniform(0.22, 1.15)
            p.setBrush(QColor(254, 223, 163, int(140 + 76 * sin(self.phase * 3 + i))))
            p.drawEllipse(P(x, y), r, r)

        def line(x1, y1, x2, y2, col="#b19676", th=0.85):
            p.setPen(QPen(QColor(col), th))
            p.drawLine(P(x1, y1), P(x2, y2))

        for i in range(3):
            ridge = QPainterPath(P(-470, 215))
            for x in range(-470, 480, 9):
                y = (
                    43
                    + i * 25
                    + 9 * sin(x / 58 + i)
                    + 21 * sin(x / 75 - i * 0.8)
                    + rng.uniform(-4, 4)
                )
                ridge.lineTo(x, y)
            ridge.lineTo(480, 245)
            p.fillPath(ridge, QColor(["#485062", "#2d4155", "#152635"][i]))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for r in (90, 99, 145, 197):
            p.setPen(QPen(QColor(231, 197, 148, 75 if r != 99 else 170), 0.65))
            p.drawEllipse(P(0, -16), r, r)
        for j in range(90):
            t = j * 2 * pi / 90
            a = 90 if j % 5 else 86
            line(
                a * cos(t),
                a * sin(t) - 16,
                96 * cos(t),
                96 * sin(t) - 16,
                "#c4a579",
                0.75,
            )
        p.save()
        p.translate(0, -16)
        p.rotate(-24)
        p.setPen(QPen(QColor("#dfbf86"), 1.0))
        p.drawEllipse(P(0, 0), 173, 40)
        p.setPen(QPen(QColor("#a99475"), 0.75))
        p.drawEllipse(P(0, 0), 213, 55)
        p.setBrush(QColor("#ffdc96"))
        p.drawEllipse(P(173 * cos(self.phase), 40 * sin(self.phase)), 3.2, 3.2)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in (-1, 1):
            for j in range(4):
                x = i * (79 + j * 26)
                ht = 54 + j * 11
                p.fillRect(R(x - 13, ht, 26, 145), QColor("#162333"))
                p.setPen(QPen(QColor("#ab946f"), 0.85))
                p.drawArc(R(x - 10, ht + 6, 20, 24), 0, 180 * 16)
                for k in (-10, 10):
                    line(x + k, ht + 18, x + k, 150)
                line(x - 13, ht, x + 13, ht)
        for y, b in [(43, 65), (49, 69), (56, 65), (62, 60)]:
            p.fillRect(R(-b, y, 2 * b, 116), QColor("#131e2e"))
            line(-b, y, b, y, "#e3bc78", 1.6)
        for i in range(-3, 4):
            x = i * 17
            p.setPen(QPen(QColor("#e0b87a"), 1.1))
            p.drawArc(R(x - 6, 69, 12, 20), 0, 180 * 16)
            for d in (-6, 6):
                line(x + d, 79, x + d, 159, "#a38e71")
        dome = QPainterPath(P(-57, 42))
        dome.cubicTo(-64, 0, -29, -9, 0, -43)
        dome.cubicTo(29, -9, 64, 0, 57, 42)
        dome.closeSubpath()
        shade = QLinearGradient(-59, 15, 59, 4)
        for a, c in [
            (0, "#956542"),
            (0.22, "#dfb877"),
            (0.44, "#ffdf9e"),
            (0.67, "#c49861"),
            (1, "#695141"),
        ]:
            shade.setColorAt(a, QColor(c))
        p.fillPath(dome, shade)
        for i in range(-9, 10):
            d = i / 9
            rib = QPainterPath(P(0, -43))
            rib.cubicTo(29 * d, -9, 64 * d, 0, 57 * d, 42)
            p.setPen(QPen(QColor(68, 46, 34, 135), 0.7))
            p.drawPath(rib)
        line(0, -43, 0, -77, "#efc988", 1.4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffdc96"))
        for r, y in [(4, -50), (2.6, -60)]:
            p.drawEllipse(P(0, y), r, r)
        for x, y, q in [(0, -80, 8), (-123, -66, 6), (100, -84, 5), (150, 17, 5)]:
            star = QPainterPath()
            for j in range(8):
                length = q if j % 2 == 0 else q * 0.28
                point = P(x + length * cos(j * pi / 4), y + length * sin(j * pi / 4))
                if j == 0:
                    star.moveTo(point)
                else:
                    star.lineTo(point)
            p.fillPath(star, QColor("#ffdc96"))
        p.restore()
        fade = QLinearGradient(w * 0.22, 0, w * 0.61, 0)
        fade.setColorAt(0, QColor("#1c2e43"))
        fade.setColorAt(1, QColor(28, 46, 67, 0))
        p.fillPath(path, fade)
        p.setPen(QPen(QColor("#3d4b5c"), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()


class Week(QWidget):
    def __init__(self, rows):
        super().__init__()
        self.rows = rows
        self.setMinimumHeight(118)
        self.setAccessibleName(", ".join(f"{d} {v} minutes" for d, v in rows))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = self.width() / 7
        h = self.height()
        peak = max([v for _, v in self.rows] + [1])
        p.setFont(font(11, "IBM Plex Mono"))
        for i, (day, v) in enumerate(self.rows):
            x = width * (i + 0.5)
            height = (h - 50) * v / peak
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#253548"))
            p.drawRoundedRect(R(x - 10, 22, 20, h - 49), 5, 5)
            if v:
                p.setBrush(QColor(GOLD if i == 6 else MINT))
                p.drawRoundedRect(R(x - 10, h - 27 - height, 20, height), 4, 4)
            p.setPen(QColor(GOLD if i == 6 else MUTED))
            p.drawText(
                R(i * width, h - 22, width, 18), Qt.AlignmentFlag.AlignCenter, day
            )
            p.drawText(R(i * width, 0, width, 18), Qt.AlignmentFlag.AlignCenter, str(v))
        p.end()
