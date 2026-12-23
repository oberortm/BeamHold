"""Painted controls: projector picture, rows, icon buttons and the shortcut sheet."""
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QHBoxLayout, QLabel, QPushButton, QRadioButton,
                              QSizePolicy, QVBoxLayout, QWidget)

from .theme import color, font

ROW = 40
INSET = 8  # Rows reach this far beyond the text edge, so their focus ring has room.
TARGET = 44


def text(content, step, muted=False, wrap=False):
    widget = QLabel(content)
    widget.setFont(font(step))
    widget.setProperty("muted", muted)
    widget.setWordWrap(wrap)
    return widget


def inset(widget):
    """Align text and pictures with the content of the rows."""
    layout = QHBoxLayout()
    layout.setContentsMargins(INSET, 0, INSET, 0)
    layout.addWidget(widget)
    return layout


def draw_icon(p, name, center):
    """Line icons on a 24 px grid."""
    p.save()
    p.translate(center - QPointF(12, 12))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    if name == "settings":
        for y, x in ((7, 16), (17, 10)):
            path.moveTo(4, y)
            path.lineTo(x - 2, y)
            path.moveTo(x + 2, y)
            path.lineTo(20, y)
            path.addEllipse(QPointF(x, y), 2, 2)
    elif name == "back":
        path.moveTo(14, 7)
        path.lineTo(9, 12)
        path.lineTo(14, 17)
    elif name == "check":
        path.moveTo(5, 12)
        path.lineTo(10, 17)
        path.lineTo(19, 8)
    elif name == "screen":
        path.addRoundedRect(QRectF(3, 5, 18, 13), 1, 1)
        path.moveTo(8, 21)
        path.lineTo(16, 21)
    p.drawPath(path)
    p.restore()


class KeyboardFocus:
    """Remember whether focus came from the keyboard. Only then a ring is drawn."""
    ring = False

    def focusInEvent(self, event):
        self.ring = event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
                                       Qt.FocusReason.ShortcutFocusReason)
        super().focusInEvent(event)

    def keyPressEvent(self, event):
        self.ring = True  # Arrow keys inside a group.
        super().keyPressEvent(event)
        self.update()

    def painter(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.ring and self.hasFocus():
            p.setPen(QPen(color("ink"), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)
        return p


class Row(KeyboardFocus):
    """Name on the left, value on the right. The whole row reacts."""
    INDENT = 0

    def setup(self, value=""):
        self.value = value
        self.setMinimumHeight(ROW)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value):
        self.value = value
        self.setAccessibleDescription(value)
        self.update()

    def sizeHint(self):
        return QSize(200, ROW)

    def minimumSizeHint(self):
        return QSize(120, ROW)

    def hitButton(self, position):
        return self.rect().contains(position)

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def paint_row(self, p):
        area = QRectF(self.rect()).adjusted(INSET + self.INDENT, 0, -INSET, 0)
        p.setFont(font("small"))
        width = min(p.fontMetrics().horizontalAdvance(self.value) + 1, area.width() / 2) if self.value else 0
        p.setPen(color("muted"))
        right = QRectF(area.right() - width, 0, width, area.height())
        p.drawText(right, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                   p.fontMetrics().elidedText(self.value, Qt.TextElideMode.ElideRight, int(width) + 1))
        p.setFont(font("text"))
        p.setPen(color("ink" if self.isEnabled() else "muted"))
        left = area.adjusted(0, 0, -width - (12 if width else 0), 0)
        p.drawText(left, Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(left.width())))


class Option(Row, QRadioButton):
    INDENT = 32

    def __init__(self, name, value=""):
        super().__init__(name)
        self.setup(value)
        self.setAccessibleDescription(value)

    def keyPressEvent(self, event):
        # Arrows only move. Otherwise passing "Live" would put the desktop on the projector.
        step = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1}.get(event.key())
        if step:
            group = [o for o in self.parentWidget().findChildren(Option) if o.isEnabled()]
            group[(group.index(self) + step) % len(group)].setFocus(Qt.FocusReason.TabFocusReason)
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = self.painter()
        self.paint_row(p)
        center = QPointF(INSET + 10, self.height() / 2)
        strong = self.isChecked() or (self.underMouse() and self.isEnabled())
        p.setPen(QPen(color("accent" if strong else "muted"), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(center, 9.25, 9.25)
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color("accent"))
            p.drawEllipse(center, 5, 5)


class Action(Row, QPushButton):
    def __init__(self, name, value="", icon=None):
        super().__init__(name)
        self.icon_name = icon
        self.INDENT = 32 if icon else 0
        self.setup(value)

    def paintEvent(self, event):
        p = self.painter()
        self.paint_row(p)
        if self.icon_name:
            p.setPen(QPen(color("ink"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            draw_icon(p, self.icon_name, QPointF(INSET + 10, self.height() / 2))


class IconButton(KeyboardFocus, QAbstractButton):
    """44 px target. `filled` is the round button that saves, `label` a text beside the icon."""

    def __init__(self, icon, name, filled=False, label=""):
        super().__init__()
        self.icon_name, self.filled, self.label = icon, filled, label
        self.setAccessibleName(name)
        self.setToolTip("" if label else name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(font("small"))
        self.setFixedSize(self.sizeHint())

    def sizeHint(self):
        extra = self.fontMetrics().horizontalAdvance(self.label) if self.label else 0
        return QSize(28 + extra if self.label else TARGET, TARGET)

    def paintEvent(self, event):
        p = self.painter()
        center = QPointF(TARGET / 2, TARGET / 2)
        if self.filled:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color("accent"))
            p.drawEllipse(center, 19 if self.ring and self.hasFocus() else 22, 19 if self.ring and self.hasFocus() else 22)
        elif self.label:
            center.setX(INSET + 3)
        else:
            center.setX(TARGET - INSET - 8)  # The icon ends at the text edge.
        p.setPen(QPen(color("on_accent" if self.filled else "ink"), 2 if self.filled else 1.6,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        draw_icon(p, self.icon_name, center)
        if self.label:
            p.drawText(QRectF(20, 0, self.width() - 20, self.height()), Qt.AlignmentFlag.AlignVCenter, self.label)


class TextButton(KeyboardFocus, QAbstractButton):
    def __init__(self, name):
        super().__init__()
        self.setText(name)
        self.setFont(font("text"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedSize(self.sizeHint())

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 18, TARGET)

    def paintEvent(self, event):
        p = self.painter()
        p.setPen(color("ink" if self.underMouse() else "muted"))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


class ScreenChoice(QWidget):
    """One display out of several, as visible options."""
    chosen = Signal(int, int)  # New and previous index, only when a person chooses.

    def __init__(self, name):
        super().__init__()
        self.setAccessibleName(name)
        self.rows = QVBoxLayout(self)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(0)
        self.options = []
        self.current = -1

    def clear(self):
        for option in self.options:
            self.rows.removeWidget(option)
            option.hide()
            option.deleteLater()
        self.options = []
        self.current = -1

    def addItem(self, name, screen, value=""):
        option = Option(name, value)
        index = len(self.options)
        option.clicked.connect(lambda: self.choose(index))
        # Qt keeps the screen. A Python reference would go stale once a window on that
        # screen is deleted, and the next start would not find the projector.
        option.setProperty("screen", screen)
        self.options.append(option)
        self.rows.addWidget(option)
        if self.current < 0:
            self.setCurrentIndex(0)

    def choose(self, index):
        previous, self.current = self.current, index
        if index != previous:
            self.chosen.emit(index, previous)

    def setCurrentIndex(self, index):
        self.current = index
        self.options[index].setChecked(True)

    def currentData(self):
        return self.options[self.current].property("screen") if self.options else None

    def currentText(self):
        return self.options[self.current].text() if self.options else ""


class OutputView(QWidget):
    """What the projector shows.

    Live there is only a word, no thumbnail: a thumbnail would be captured itself
    and change the desktop without end. Frozen, this is the held picture.
    """

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.fill, self.message, self.picture, self.scaled = "empty", "", None, None

    def resizeEvent(self, event):
        self.setFixedHeight(round(self.width() * 9 / 16))

    def sizeHint(self):
        return QSize(326, 183)

    def show_state(self, fill, message="", picture=None):
        self.fill, self.message, self.picture, self.scaled = fill, message, picture, None
        self.setAccessibleName("Bild am Beamer: " + (message or ("Standbild" if picture else "schwarz" if fill == "black" else "aus")))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        area = QRectF(self.rect())
        p.fillRect(area, Qt.GlobalColor.black if self.fill == "black" or self.picture else color(self.fill))
        if self.picture:
            self.paint_picture(p, area)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(color("line"), 1.5))
        p.drawRect(area.adjusted(.75, .75, -.75, -.75))
        if self.message:
            p.setPen(color("ink"))
            box = area.adjusted(24, 12, -24, -12)
            flags = Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap
            p.setFont(font("text"))
            if p.fontMetrics().boundingRect(box.toRect(), flags, self.message).height() > 72:
                p.setFont(font("small"))  # Longer error messages.
            p.drawText(box, flags, self.message)

    def paint_picture(self, p, area):
        ratio = self.devicePixelRatioF()
        size = (area.size() * ratio).toSize()
        if self.scaled is None or self.scaled[0] != size:
            self.scaled = size, self.picture.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                                    Qt.TransformationMode.SmoothTransformation)
        image = self.scaled[1]
        w, h = image.width() / ratio, image.height() / ratio
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(area.center().x() - w / 2, area.center().y() - h / 2, w, h), image)


class BottomSheet(QWidget):
    """Sheet over the window: content first, cancel and check mark at the bottom right."""
    saved = Signal()
    cancelled = Signal()

    def __init__(self, parent, title, field):
        super().__init__(parent)
        self.field = field
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch(1)
        self.panel = QWidget()
        outer.addWidget(self.panel)
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(4)
        label = text(title, "small", muted=True)
        label.setBuddy(field)
        layout.addWidget(label)
        layout.addWidget(field)
        self.problem = text("", "small", wrap=True)
        self.problem.hide()
        layout.addWidget(self.problem)
        layout.addSpacing(20)
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addStretch(1)
        self.cancel = TextButton("Abbrechen")
        self.cancel.clicked.connect(self.cancelled)
        self.save = IconButton("check", "Übernehmen", filled=True)
        self.save.clicked.connect(self.saved)
        row.addWidget(self.cancel)
        row.addWidget(self.save)
        layout.addLayout(row)
        parent.installEventFilter(self)
        self.hide()

    def open(self):
        self.show_problem("")
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.field.setFocus(Qt.FocusReason.OtherFocusReason)

    def show_problem(self, message):
        self.problem.setText(message)
        self.problem.setVisible(bool(message))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())
        return False

    def focusNextPrevChild(self, forward):
        # Focus stays in the open sheet.
        stops = [self.field, self.cancel, self.save]
        here = next((i for i, w in enumerate(stops) if w.hasFocus() or w.isAncestorOf(self.focusWidget() or self)), 0)
        stops[(here + (1 if forward else -1)) % 3].setFocus(
            Qt.FocusReason.TabFocusReason if forward else Qt.FocusReason.BacktabFocusReason)
        return True

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if not self.panel.geometry().contains(event.position().toPoint()):
            self.cancelled.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        shade = color("ink")
        shade.setRgb(0, 0, 0, 61)
        p.fillRect(self.rect(), shade)
        area = QRectF(self.panel.geometry())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color("ground"))
        p.drawRoundedRect(area.adjusted(0, 0, 0, 24), 24, 24)
