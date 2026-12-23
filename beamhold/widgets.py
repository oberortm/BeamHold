"""Painted controls: the two screens, the freeze button and the display selector."""
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QComboBox, QPushButton, QSizePolicy, QStyle,
                              QStyleOptionButton, QStylePainter, QWidget)

from .model import Mode
from .theme import color

GAP = 76  # Space for the cable. The selectors below use the same columns.


class ScreenPair(QWidget):
    """Laptop and projector side by side.

    Live, both screens look the same and the cable is closed. Frozen, the cable
    opens and the projector shows the held picture. No live thumbnail on purpose:
    it would be captured itself and change the desktop without end.
    """

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.mode = Mode.STOPPED
        self.demo = False
        self.connected = False
        self.ratios = (16 / 9, 16 / 9)
        self.picture = None
        self.scaled = None
        self.opening = 0.0
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(180)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.set_opening)

    def sizeHint(self):
        return QSize(564, 178)

    def set_opening(self, value):
        self.opening = value
        self.update()

    def set_screens(self, ratios, connected):
        self.ratios = ratios
        self.connected = connected
        self.update()

    def set_state(self, mode, demo=False, picture=None):
        self.mode, self.demo = mode, demo
        self.picture, self.scaled = picture, None
        target = 1.0 if mode == Mode.FROZEN else 0.0
        if self.animation.endValue() != target:
            self.animation.stop()
            self.animation.setStartValue(self.opening)
            self.animation.setEndValue(target)
            if self.isVisible() and self.style().styleHint(QStyle.StyleHint.SH_Widget_Animate, None, self):
                self.animation.start()
            else:
                self.set_opening(target)
        texts = self.texts()
        self.setAccessibleName(f"Laptop: {texts[0]}. {'Testfenster' if demo else 'Beamer'}: {texts[1] or 'Standbild'}.")
        self.update()

    def texts(self):
        source = "Testbild" if self.demo else "Dein Bildschirm"
        return {
            Mode.STOPPED: (source, "Aus" if self.connected else "Kein Beamer erkannt"),
            Mode.STARTING: (source, "Wartet auf das erste Bild"),
            Mode.LIVE: (source, source),
            Mode.FROZEN: ("Läuft weiter" if self.demo else "Nur für dich", None if self.picture else "Standbild"),
            Mode.BLACK: ("Läuft weiter" if self.demo else "Nur für dich", "Schwarz"),
            Mode.ERROR: (source, "Aus"),
        }[self.mode]

    def fit(self, left, ratio):
        """Largest screen of this shape in its column, standing on a common line."""
        width, height = (self.width() - GAP) / 2 - 10, self.height() - 22
        w = min(width, height * ratio)
        h = w / ratio
        return QRectF(left + 5 + (width - w) / 2, 8 + height - h, w, h)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        column = (self.width() - GAP) / 2
        laptop = self.fit(0, self.ratios[0])
        beamer = self.fit(column + GAP, self.ratios[1])
        texts = self.texts()
        self.paint_laptop(p, laptop, texts[0])
        self.paint_beamer(p, beamer, texts[1])
        self.paint_cable(p, laptop.right() + 9, beamer.left() - 9,
                         max(laptop.center().y(), beamer.center().y()))

    def paint_text(self, p, rect, text, tone):
        p.setPen(color(tone) if isinstance(tone, str) else tone)
        p.drawText(rect.adjusted(12, 8, -12, -8), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text)

    def paint_laptop(self, p, rect, text):
        p.setPen(QPen(color("bezel"), 5))
        p.setBrush(color("live_fill" if self.mode == Mode.LIVE else "field"))
        p.drawRoundedRect(rect.adjusted(2.5, 2.5, -2.5, -2.5), 7, 7)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color("bezel"))
        base = QPainterPath(QPointF(rect.left() - 5, rect.bottom() + 2))
        base.lineTo(rect.right() + 5, rect.bottom() + 2)
        base.lineTo(rect.right() - 3, rect.bottom() + 9)
        base.lineTo(rect.left() + 3, rect.bottom() + 9)
        base.closeSubpath()
        p.drawPath(base)
        self.paint_text(p, rect, text, "ink")

    def paint_beamer(self, p, rect, text):
        off = self.mode in (Mode.STOPPED, Mode.ERROR, Mode.STARTING)
        edge = {Mode.LIVE: "live", Mode.FROZEN: "hold", Mode.BLACK: "bezel"}.get(self.mode, "edge")
        inner = rect.adjusted(2, 2, -2, -2)
        if self.mode == Mode.BLACK:
            fill = Qt.GlobalColor.black
        else:
            fill = color("live_fill" if self.mode == Mode.LIVE else "empty")
        p.fillRect(inner, fill)
        if self.mode == Mode.FROZEN and self.picture:
            self.paint_picture(p, inner)
        pen = QPen(color(edge), 1.5 if off else 4)
        if off:
            pen.setDashPattern([4, 3])
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(inner)
        # The rail a projection screen hangs from.
        p.setPen(QPen(color("edge" if off else "bezel"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(rect.left() - 2, rect.top() - 2), QPointF(rect.right() + 2, rect.top() - 2))
        if text:
            tone = Qt.GlobalColor.white if self.mode == Mode.BLACK else "muted" if off else "ink"
            self.paint_text(p, rect, text, tone)

    def paint_picture(self, p, rect):
        p.fillRect(rect, Qt.GlobalColor.black)
        ratio = self.devicePixelRatioF()
        size = (rect.size() * ratio).toSize()
        if self.scaled is None or self.scaled[0] != size:
            self.scaled = size, self.picture.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                                    Qt.TransformationMode.SmoothTransformation)
        image = self.scaled[1]
        w, h = image.width() / ratio, image.height() / ratio
        p.drawImage(QRectF(rect.center().x() - w / 2, rect.center().y() - h / 2, w, h), image)

    def paint_cable(self, p, left, right, y):
        middle = (left + right) / 2
        connected = self.mode in (Mode.LIVE, Mode.FROZEN)
        tone = color({Mode.LIVE: "live", Mode.FROZEN: "hold"}.get(self.mode, "edge"))
        pen = QPen(tone, 3 if connected else 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        if not connected:
            pen.setDashPattern([1, 3])
        p.setPen(pen)
        space = 14 * self.opening
        p.drawLine(QPointF(left, y), QPointF(middle - space, y))
        p.drawLine(QPointF(middle + space, y), QPointF(right, y))
        if self.mode == Mode.LIVE:
            arrow = QPainterPath(QPointF(right - 7, y - 7))
            arrow.lineTo(right, y)
            arrow.lineTo(right - 7, y + 7)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(arrow)
        if self.opening > 0:
            height = 22 * self.opening
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(tone)
            for x in (middle - 7, middle + 2):
                p.drawRoundedRect(QRectF(x, y - height / 2, 5, height), 1.5, 1.5)


class ScreenSelect(QComboBox):
    """Combo box with a drawn arrow, because the stylesheet removes the native one."""

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(color("ink" if self.isEnabled() else "edge"), 1.6,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        x, y = self.width() - 18, self.height() / 2
        p.drawPolyline([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)])


class KeyButton(QPushButton):
    """Button with a visible focus ring when filled, and its shortcut shown as a key."""

    def __init__(self, text):
        super().__init__(text)
        self.key = ""
        self.ring = False

    def focusInEvent(self, event):
        # Like native buttons: a ring for keyboard users, none after a click or at start.
        self.ring = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
                                       Qt.FocusReason.ShortcutFocusReason)
        super().focusInEvent(event)

    def set_key(self, key):
        self.key = key
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        size = super().sizeHint()
        if self.key:
            size.setWidth(size.width() + self.fontMetrics().horizontalAdvance(self.key) + 28)
        return size

    def paintEvent(self, event):
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""
        p = QStylePainter(self)
        p.drawControl(QStyle.ControlElement.CE_PushButton, option)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        metrics = self.fontMetrics()
        text_width = metrics.horizontalAdvance(self.text())
        key_width = metrics.horizontalAdvance(self.key) + 14 if self.key else 0
        x = (self.width() - text_width - (key_width + 12 if key_width else 0)) / 2
        primary = bool(self.property("primary"))
        p.setPen(color("muted" if not self.isEnabled() else "on_action" if primary else "ink"))
        if primary and self.ring and self.hasFocus():
            p.drawRoundedRect(QRectF(self.rect()).adjusted(4.5, 4.5, -4.5, -4.5), 4, 4)
        p.drawText(QRectF(x, 0, text_width + 2, self.height()), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.key:
            box = QRectF(x + text_width + 12, (self.height() - 24) / 2, key_width, 24)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(box, 5, 5)
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, self.key)
