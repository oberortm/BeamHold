"""Desktop UI and local rendering. No OBS, network service or video encoder."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import time

# Qt's FFmpeg backend provides QScreenCapture on supported desktop systems.
os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")

from PySide6.QtCore import (Qt, QObject, Signal, Slot, QTimer, QSettings,
                           QStandardPaths, QLockFile, QCoreApplication)
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QKeySequence, QPainter,
                          QPixmap, QAction, QGuiApplication)
from PySide6.QtMultimedia import QMediaCaptureSession, QScreenCapture, QVideoSink, QVideoFrame
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtNetwork import QLocalServer
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QLabel, QPushButton,
                              QVBoxLayout, QHBoxLayout, QComboBox, QFrame,
                              QKeySequenceEdit, QSystemTrayIcon, QMenu, QMessageBox)

from . import __version__
from .model import Mode, ProjectionState
from .hotkeys import APP_ID, HotkeyService, parse_shortcut
from .control import SERVER_NAME, COMMANDS, send_command
from .cursor import CursorCompositor, cursor_provider


def icon(color="#82e4c4"):
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#142422"))
    p.drawRoundedRect(0, 0, 64, 64, 16, 16)
    p.setBrush(QColor(color))
    p.drawRoundedRect(17, 15, 10, 34, 3, 3)
    p.drawRoundedRect(37, 15, 10, 34, 3, 3)
    p.end()
    return QIcon(pix)


class FrameMailbox(QObject):
    """Coalesce producer frames. There can be only ONE pending GUI notification."""
    ready = Signal()

    def __init__(self):
        super().__init__()
        self.lock = threading.Lock()
        self.latest = None
        self.pending = False

    @Slot(QVideoFrame)
    def put(self, frame):
        if not frame.isValid():
            return
        with self.lock:
            self.latest = QVideoFrame(frame)
            signal = not self.pending
            self.pending = True
        if signal:
            self.ready.emit()

    def take(self):
        with self.lock:
            result = self.latest
            self.latest = None
            self.pending = False
        return result

    def clear(self):
        self.take()


class Projector(QWidget):
    closed = Signal()
    placement_failed = Signal(str)

    def __init__(self, demo=False):
        super().__init__()
        self.demo = demo
        self.target_screen = None
        self.protected_screen = None
        self.placement_rejected = False
        self.setWindowTitle("BeamHold · Testausgabe" if demo else "BeamHold · Beamer")
        if not demo:
            flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus
            if QGuiApplication.platformName() == "xcb":
                # X11 window managers may move, shrink or tile a managed window
                # after it is mapped. The output must stay exactly on its monitor.
                flags |= Qt.WindowType.BypassWindowManagerHint
            self.setWindowFlags(flags)
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet("background: black;")
        self.video = QVideoWidget(self)
        self.video.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
        self.video.setCursor(Qt.CursorShape.BlankCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.video)
        self.setCursor(Qt.CursorShape.BlankCursor)

    def show_on(self, screen, protected_screen):
        self.target_screen = screen
        self.protected_screen = protected_screen
        if screen is protected_screen or screen.geometry().intersects(protected_screen.geometry()):
            self.reject_placement()
            return
        # Keep the window invisible until its native geometry has been set.
        self.setScreen(screen)
        self.winId()
        # QWidget defers geometry updates while hidden. Set the native window
        # too, so its monitor and geometry are correct before the first show.
        self.windowHandle().setScreen(screen)
        self.setGeometry(screen.geometry())
        self.windowHandle().setGeometry(screen.geometry())
        if QGuiApplication.platformName().lower().startswith("wayland"):
            # Wayland places fullscreen surfaces using the requested output.
            self.showFullScreen()
        else:
            # A borderless, screen-sized window avoids fullscreen relocation
            # to the primary display on Windows and X11.
            if not self.placement_is_safe():
                self.reject_placement()
                return
            self.show()
        self.windowHandle().screenChanged.connect(self.check_placement)
        self.check_placement()
        QTimer.singleShot(0, self.check_placement)

    def placement_is_safe(self):
        if self.target_screen not in QGuiApplication.screens() or self.protected_screen not in QGuiApplication.screens():
            return False
        if self.screen() is not self.target_screen:
            return False
        if QGuiApplication.platformName().lower().startswith("wayland"):
            return self.screen() is not self.protected_screen
        return (self.target_screen.geometry().contains(self.frameGeometry())
                and not self.frameGeometry().intersects(self.protected_screen.geometry()))

    def check_placement(self, *_):
        if self.target_screen is not None and not self.placement_rejected and not self.placement_is_safe():
            self.reject_placement()

    def reject_placement(self):
        self.placement_rejected = True
        self.hide()
        self.placement_failed.emit("Ausgabe gestoppt: Das Beamerfenster konnte nicht sicher auf dem gewählten Monitor platziert werden.")

    def display(self, frame):
        self.video.videoSink().setVideoFrame(frame)

    def black(self):
        image = QImage(16, 9, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.black)
        self.display(QVideoFrame(image))

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)


STYLE = """
QMainWindow, QWidget#root { background: #fafaf9; }
QWidget { font-family: 'Segoe UI', 'Noto Sans', sans-serif; font-size: 13px; color: #202522; }
QLabel { background: transparent; }
QLabel#title { font-size: 23px; font-weight: 600; }
QLabel#muted, QLabel#small { color: #707670; font-size: 12px; }
QLabel#status { font-size: 13px; font-weight: 600; padding: 5px 0; }
QFrame#divider { background: #e3e5e1; border: none; max-height: 1px; }
QPushButton { background: #ffffff; border: 1px solid #d9ddd7; border-radius: 6px; padding: 9px 13px; font-weight: 500; }
QPushButton:hover { background: #f0f2ee; border-color: #b4beb5; }
QPushButton:pressed { background: #e5e9e2; }
QPushButton:disabled { color: #b0b5ae; border-color: #e4e6e1; background: #f6f7f4; }
QPushButton#primary { background: #253d32; color: #ffffff; border-color: #253d32; }
QPushButton#primary:hover { background: #355342; }
QPushButton#primary:disabled { background: #e1e7df; color: #9aa697; border-color: #e1e7df; }
QPushButton#quiet { color: #707670; border: none; background: transparent; padding: 5px 0; text-align: left; }
QPushButton#quiet:hover { color: #253d32; }
QComboBox, QKeySequenceEdit { background: #ffffff; border: 1px solid #d9ddd7; border-radius: 6px; padding: 7px; min-height: 22px; }
QComboBox:disabled, QKeySequenceEdit:disabled { color: #8c938a; background: #f3f4f0; }
QComboBox QAbstractItemView { background: #ffffff; color: #202522; selection-background-color: #e1e9df; selection-color: #202522; }
QComboBox::drop-down { border: none; width: 22px; }
QLineEdit { background: transparent; border: none; }
QMenu { background: #ffffff; border: 1px solid #d9ddd7; }
QMenu::item { padding: 8px 20px; }
QMenu::item:selected { background: #e1e9df; }
"""


def label(text, name=None, wrap=False):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    widget.setWordWrap(wrap)
    return widget


class MainWindow(QMainWindow):
    def __init__(self, no_hotkey=False):
        super().__init__()
        self.setWindowTitle("BeamHold " + __version__)
        self.setWindowIcon(icon())
        self.resize(580, 470)
        self.setMinimumWidth(520)
        self.settings = QSettings()
        self.state = ProjectionState()
        self.projector = None
        self.capture = None
        self.session = None
        self.sink = None
        self.source_screen = None
        self.target_screen = None
        self.protected_screen = None
        self.demo = False
        self.closing = False
        self.failure = ""
        self.started_at = 0.0
        self.first_frame_at = None
        self.frames = 0
        self.last_frames = 0
        self.interval_at = time.monotonic()
        self.rate = 0.0
        self.wayland = QGuiApplication.platformName().lower().startswith("wayland")
        self.mailbox = FrameMailbox()
        self.mailbox.ready.connect(self.on_frame, Qt.ConnectionType.QueuedConnection)
        self.demo_timer = QTimer(self)
        self.demo_timer.setInterval(16)
        self.demo_timer.timeout.connect(self.demo_frame)
        self.hotkey = HotkeyService(self)
        self.cursor_reader = cursor_provider()
        self.cursor_compositor = CursorCompositor()
        self.cursor_timer = QTimer(self)
        self.cursor_timer.setInterval(16)
        self.cursor_timer.timeout.connect(self.update_cursor)
        if self.cursor_reader:
            self.cursor_timer.start()
        self.hotkey.triggered.connect(self.toggle)
        self.hotkey.status.connect(self.hotkey_status)
        self.build_ui()
        self.build_tray()
        self.refresh_screens()
        QApplication.instance().screenAdded.connect(self.screens_changed)
        QApplication.instance().screenRemoved.connect(self.screens_changed)
        self.watched_screens = set()
        self.watch_screens()
        self.stats_timer = QTimer(self)
        self.stats_timer.setInterval(1000)
        self.stats_timer.timeout.connect(self.update_stats)
        self.stats_timer.start()
        self.update_ui()
        if not no_hotkey:
            QTimer.singleShot(150, self.apply_hotkey)

    def build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(label("BeamHold", "title"))
        header.addStretch()
        self.status_title = label("Bereit", "status")
        header.addWidget(self.status_title)
        layout.addLayout(header)
        self.status_detail = label("", "muted", True)
        layout.addWidget(self.status_detail)
        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFixedHeight(1)
        layout.addWidget(divider)
        layout.addSpacing(4)

        row = QHBoxLayout()
        for title, attr in (("Laptop · Quelle", "source_combo"), ("Beamer · Ausgabe", "target_combo")):
            col = QVBoxLayout()
            col.addWidget(label(title, "small"))
            combo = QComboBox()
            combo.setMinimumContentsLength(16)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setAccessibleName(title)
            setattr(self, attr, combo)
            col.addWidget(combo)
            row.addLayout(col, 1)
        layout.addLayout(row)
        self.screen_hint = label("", "small", True)
        layout.addWidget(self.screen_hint)

        layout.addWidget(label("Shortcut", "small"))
        row = QHBoxLayout()
        self.key_edit = QKeySequenceEdit(QKeySequence(self.settings.value("hotkey", "Ctrl+Alt+F")))
        self.key_edit.setMaximumSequenceLength(1)
        self.key_edit.setAccessibleName("Freeze-Shortcut")
        row.addWidget(self.key_edit, 1)
        self.key_button = QPushButton("Übernehmen")
        self.key_button.clicked.connect(self.apply_hotkey)
        row.addWidget(self.key_button)
        layout.addLayout(row)
        self.key_status = label("Shortcut wird vorbereitet …", "small", True)
        layout.addWidget(self.key_status)

        row = QHBoxLayout()
        self.start_button = QPushButton("Starten")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self.start_or_stop)
        self.freeze_button = QPushButton("Einfrieren")
        self.freeze_button.clicked.connect(self.toggle)
        self.black_button = QPushButton("Schwarz")
        self.black_button.clicked.connect(self.black)
        row.addWidget(self.start_button, 1)
        row.addWidget(self.freeze_button, 1)
        row.addWidget(self.black_button)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.demo_button = QPushButton("Demo ohne Beamer")
        self.demo_button.setObjectName("quiet")
        self.demo_button.clicked.connect(self.start_demo)
        row.addWidget(self.demo_button)
        row.addStretch()
        hide = QPushButton("Minimieren")
        hide.setObjectName("quiet")
        hide.clicked.connect(self.showMinimized)
        row.addWidget(hide)
        layout.addLayout(row)
        layout.addStretch()
        self.stats = label("Nur lokal", "small", True)
        layout.addWidget(self.stats)
        self.setStyleSheet(STYLE)

    def build_tray(self):
        self.tray = QSystemTrayIcon(icon(), self)
        menu = QMenu()
        for text, action in (("BeamHold öffnen", self.show_panel), ("Standbild / Live", self.toggle), ("Ausgabe schwarz", self.black), ("Beenden", self.close)):
            item = QAction(text, self)
            item.triggered.connect(action)
            menu.addAction(item)
        self.tray_menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_panel() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def show_panel(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def refresh_screens(self):
        screens = QGuiApplication.screens()
        old_source = self.source_combo.currentData()
        old_target = self.target_combo.currentData()
        for combo in (self.source_combo, self.target_combo):
            combo.clear()
            for i, screen in enumerate(screens):
                size = screen.size()
                combo.addItem(f"{i + 1} · {screen.name()} · {size.width()}×{size.height()}", screen)
        if not screens:
            return
        preferred = self.screen() if self.screen() in screens else QGuiApplication.primaryScreen()
        source = screens.index(old_source) if old_source in screens else screens.index(preferred)
        self.source_combo.setCurrentIndex(source)
        target = screens.index(old_target) if old_target in screens and old_target is not screens[source] else next((i for i in range(len(screens)) if i != source), source)
        self.target_combo.setCurrentIndex(target)
        if self.wayland:
            self.source_combo.setEnabled(False)
            self.screen_hint.setText("Wayland: Laptop im Freigabedialog wählen. Beamer auf „Erweitern“ stellen.")
        else:
            self.screen_hint.setText("Beamer im System auf „Erweitern“ stellen." if len(screens) > 1 else "Ein Bildschirm erkannt. Beamer anschließen und „Erweitern“ wählen.")

    def watch_screens(self):
        for screen in QGuiApplication.screens():
            if screen not in self.watched_screens:
                screen.geometryChanged.connect(self.topology_changed)
                self.watched_screens.add(screen)

    def topology_changed(self, *_):
        if self.capture:
            self.fail("Bildschirmanordnung geändert. Quelle und Beamer prüfen und neu starten.", close_output=True)

    def screens_changed(self, *_):
        if self.capture:
            self.fail("Bildschirm verbunden oder getrennt. Quelle und Beamer prüfen und neu starten.", close_output=True)
        if self.projector and not self.demo:
            self.dispose_projector()
        self.refresh_screens()
        self.watch_screens()
        self.update_ui()

    def apply_hotkey(self):
        text = self.key_edit.keySequence().toString(QKeySequence.SequenceFormat.PortableText)
        try:
            parse_shortcut(text)
        except ValueError as exc:
            self.hotkey_status(False, str(exc))
            return
        self.settings.setValue("hotkey", text)
        self.key_status.setText("Shortcut wird registriert …")
        self.hotkey.start(text, self.wayland)

    @Slot(bool, str)
    def hotkey_status(self, ok, message):
        self.key_status.setText(message)
        self.key_status.setStyleSheet("color: #3f7053;" if ok else "color: #95651e;")

    def dispose_projector(self):
        if self.projector:
            self.projector.closed.disconnect()
            self.projector.close()
            self.projector.deleteLater()
            self.projector = None

    def setup_output(self, demo=False):
        self.dispose_projector()
        self.projector = Projector(demo)
        self.projector.closed.connect(self.output_closed)
        self.projector.placement_failed.connect(self.output_misplaced, Qt.ConnectionType.QueuedConnection)
        if demo:
            self.projector.resize(900, 506)
            self.projector.show()
        # Real output stays hidden until the first captured frame arrives.

    def output_misplaced(self, message):
        self.fail(message, close_output=True)
        self.show_panel()

    def start_or_stop(self):
        if self.state.mode not in (Mode.STOPPED, Mode.ERROR):
            self.stop()
        else:
            self.start_capture()

    def begin(self, demo=False):
        self.failure = ""
        self.demo = demo
        self.state.start()
        self.frames = self.last_frames = 0
        self.started_at = self.interval_at = time.monotonic()
        self.first_frame_at = None
        self.setup_output(demo)
        self.update_ui()

    def start_capture(self):
        source = self.source_combo.currentData()
        target = self.target_combo.currentData()
        screens = QGuiApplication.screens()
        if len(screens) < 2 or source not in screens or target not in screens:
            self.failure = "Zwei getrennte Anzeigen nötig: Monitor anschließen und Win+P → Erweitern wählen. BeamHold spiegelt danach deinen Laptop." if sys.platform == "win32" else "Monitor anschließen und im System „Erweitern“ wählen. BeamHold spiegelt danach deinen Laptop."
            self.update_ui()
            return
        if source is target or source.geometry().intersects(target.geometry()):
            self.failure = "Quelle und Ausgabe müssen getrennte, nicht überlappende Bildschirme sein. Im System „Erweitern“ wählen."
            self.update_ui()
            return
        if target is self.screen():
            self.failure = "Als Beamer ist dein Bedienbildschirm gewählt. BeamHold auf dem Laptop öffnen und den anderen Monitor als Beamer auswählen."
            self.update_ui()
            return
        self.source_screen, self.target_screen = source, target
        self.protected_screen = self.screen() if self.wayland else source
        self.begin()
        self.session = QMediaCaptureSession(self)
        self.capture = QScreenCapture(self)
        self.sink = QVideoSink(self)
        self.session.setScreenCapture(self.capture)
        self.session.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self.mailbox.put, Qt.ConnectionType.DirectConnection)
        self.capture.errorOccurred.connect(lambda error, message: self.fail("Bildschirmaufnahme fehlgeschlagen: " + message))
        if not self.wayland:
            self.capture.setScreen(source)
        # PipeWire treats this as a fixed rate, so a 59.95 or 30 Hz source offered
        # by the Wayland desktop would fail to negotiate. Let the desktop decide.
        if not self.wayland and hasattr(self.capture, "setMaximumFrameRate"):
            self.capture.setMaximumFrameRate(60.0)
        self.capture.start()

    def start_demo(self):
        if self.state.mode not in (Mode.STOPPED, Mode.ERROR):
            self.stop()
        self.begin(True)
        self.demo_timer.start()
        self.demo_frame()

    def demo_frame(self):
        elapsed = time.monotonic() - self.started_at
        image = QImage(1280, 720, QImage.Format.Format_RGB32)
        image.fill(QColor("#142922"))
        p = QPainter(image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor("#82e4c4"))
        p.setFont(QFont("Segoe UI", 20))
        p.drawText(80, 110, "BEAMHOLD / TESTBILD")
        p.setPen(QColor("#f1f8f5"))
        p.setFont(QFont("Segoe UI", 76, QFont.Weight.Bold))
        p.drawText(80, 300, f"{elapsed:07.2f} s")
        p.setFont(QFont("Segoe UI", 24))
        p.drawText(80, 390, "Dein Shortcut hält dieses Bild fest.")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#82e4c4"))
        p.drawRoundedRect(80 + int(elapsed * 160) % 950, 510, 70, 70, 16, 16)
        p.setPen(QColor("#9bb9ac"))
        p.setFont(QFont("Segoe UI", 18))
        p.drawText(80, 660, "Simulation · keine Bildschirmaufnahme")
        p.end()
        self.mailbox.put(QVideoFrame(image))

    @Slot()
    def on_frame(self):
        frame = self.mailbox.take()
        if frame is None or not self.projector:
            return
        previous = self.state.mode
        if self.cursor_reader and not self.demo:
            self.cursor_compositor.receive(frame)
            if self.state.mode in (Mode.STARTING, Mode.LIVE):
                try:
                    frame = self.compose_cursor()
                except RuntimeError as exc:
                    self.fail(str(exc))
                    return
        output = self.state.receive(frame)
        self.frames += 1
        if self.first_frame_at is None:
            self.first_frame_at = time.monotonic()
        if output is not None:
            self.projector.display(output)
            if not self.demo and not self.projector.isVisible() and not self.projector.placement_rejected:
                self.projector.show_on(self.target_screen, self.protected_screen)
        if self.state.mode != previous:
            self.update_ui()

    @staticmethod
    def snapshot(frame):
        image = frame.toImage()
        if image.isNull():
            raise RuntimeError("Das letzte Bild konnte nicht festgehalten werden.")
        return QVideoFrame(image.copy())

    def update_cursor(self):
        if (self.state.mode != Mode.LIVE or self.demo or not self.cursor_reader
                or not self.projector or not self.projector.isVisible()
                or self.source_screen not in QGuiApplication.screens()):
            return
        try:
            frame = self.compose_cursor()
            if frame is not None:
                self.projector.display(self.state.receive(frame))
        except RuntimeError as exc:
            self.fail(str(exc))

    def compose_cursor(self, force=False):
        return self.cursor_compositor.compose(
            self.cursor_reader.sample(), self.source_screen.geometry(), force)

    def freeze(self):
        try:
            if self.state.freeze(self.snapshot):
                self.projector.display(self.state.presented)
        except Exception as exc:
            self.fail(str(exc))
        self.update_ui()

    def live(self):
        if (self.state.mode in (Mode.FROZEN, Mode.BLACK) and self.cursor_reader
                and not self.demo and self.cursor_compositor.frame is not None):
            try:
                self.state.latest = self.compose_cursor(force=True)
            except RuntimeError as exc:
                self.fail(str(exc))
                return
        output = self.state.live()
        if output is not None and self.projector:
            self.projector.display(output)
            self.update_cursor()
        self.update_ui()

    @Slot()
    def toggle(self):
        if self.state.mode == Mode.LIVE:
            self.freeze()
        elif self.state.mode in (Mode.FROZEN, Mode.BLACK):
            self.live()

    def black(self):
        if self.state.black() and self.projector:
            self.projector.black()
        self.update_ui()

    def release_capture(self):
        self.demo_timer.stop()
        self.cursor_compositor.reset()
        if self.capture:
            capture, session, sink = self.capture, self.session, self.sink
            self.capture = self.session = self.sink = None
            capture.errorOccurred.disconnect()
            sink.videoFrameChanged.disconnect()
            capture.stop()
            session.setScreenCapture(None)
            session.setVideoSink(None)
            capture.deleteLater()
            session.deleteLater()
            sink.deleteLater()
        self.mailbox.clear()

    def stop(self, error=False, close_output=False):
        self.state.stop(error)
        if not error or close_output:
            self.dispose_projector()
        elif self.projector:
            self.projector.black()
        self.release_capture()
        self.update_ui()

    def fail(self, message, close_output=False):
        self.failure = message
        self.stop(error=True, close_output=close_output)

    def output_closed(self):
        # Avoid recursively closing the widget from its own closeEvent.
        projector, self.projector = self.projector, None
        if projector:
            projector.deleteLater()
        self.stop()
        self.show_panel()

    def update_stats(self):
        now = time.monotonic()
        self.rate = (self.frames - self.last_frames) / max(0.01, now - self.interval_at)
        self.interval_at, self.last_frames = now, self.frames
        active = self.state.mode not in (Mode.STOPPED, Mode.ERROR)
        self.stats.setText((f"{'Demo' if self.demo else 'Nur lokal'} · {self.rate:.0f} neue Bilder/s" if active else "Nur lokal · keine Aufzeichnung"))
        # Static desktops may produce zero new frames. That is not a capture error.
        if self.state.mode == Mode.STARTING and now - self.started_at > 15:
            self.status_detail.setText("Warte auf das erste Bild. Unter Wayland den Bildschirm im Freigabedialog auswählen; bei Problemen stoppen und erneut starten.")

    def update_ui(self):
        mode = self.state.mode
        title, detail, color = {
            Mode.STOPPED: ("Bereit", "Deinen Bildschirm zeigen. Mit einem Shortcut anhalten.", "#707670"),
            Mode.STARTING: ("Verbinden …", "Warte auf das erste Bild.", "#707670"),
            Mode.LIVE: ("● Live", "Dein Bildschirm ist auf der Ausgabe sichtbar.", "#3f7053"),
            Mode.FROZEN: ("● Standbild", "Das Bild steht. Du kannst am Laptop weiterarbeiten.", "#95651e"),
            Mode.BLACK: ("Schwarz", "Die Ausgabe ist schwarz.", "#707670"),
            Mode.ERROR: ("Angehalten", "Verbindung und Bildschirmfreigabe prüfen.", "#95651e"),
        }[mode]
        self.status_title.setText(title + (" · Demo" if self.demo and mode not in (Mode.STOPPED, Mode.ERROR) else ""))
        self.status_title.setStyleSheet("color: " + color)
        self.status_detail.setText(self.failure or detail)
        active = mode not in (Mode.STOPPED, Mode.ERROR)
        self.start_button.setText("Stoppen" if active else "Starten")
        self.freeze_button.setText("Wieder live" if mode in (Mode.FROZEN, Mode.BLACK) else "Einfrieren")
        self.freeze_button.setEnabled(mode in (Mode.LIVE, Mode.FROZEN, Mode.BLACK) and self.state.latest is not None)
        self.black_button.setEnabled(active)
        self.demo_button.setEnabled(not active)
        self.source_combo.setEnabled(not active and not self.wayland)
        self.target_combo.setEnabled(not active)
        self.tray.setIcon(icon(color))
        self.tray.setToolTip("BeamHold · " + title)

    def status_data(self):
        def screen_data(screen):
            if screen not in QGuiApplication.screens():
                return None
            rect = screen.geometry()
            return {"name": screen.name(), "geometry": [rect.x(), rect.y(), rect.width(), rect.height()]}
        return {"ok": True, "mode": self.state.mode.value, "demo": self.demo, "frames_received": self.frames,
                "capture_fps": round(self.rate, 1), "error": self.failure,
                "shortcut_status": self.key_status.text(), "platform": QGuiApplication.platformName(),
                "version": __version__, "screens": [screen_data(s) for s in QGuiApplication.screens()],
                "source": screen_data(self.source_screen), "target": screen_data(self.target_screen),
                "output_screen": screen_data(self.projector.screen()) if self.projector else None,
                "output_visible": bool(self.projector and self.projector.isVisible()),
                "cursor_embedded": bool(self.cursor_reader and not self.demo),
                "cursor_visible": self.cursor_compositor.cursor_visible and self.state.mode in (Mode.LIVE, Mode.FROZEN)}

    def command(self, cmd):
        actions = {"toggle": self.toggle, "freeze": self.freeze, "live": self.live, "black": self.black, "show": self.show_panel}
        if cmd in actions:
            actions[cmd]()
        elif cmd == "quit":
            QTimer.singleShot(100, self.close)
        elif cmd != "status":
            return {"ok": False, "error": "Unbekannter Befehl"}
        return self.status_data()

    def closeEvent(self, event):
        self.closing = True
        self.stop()
        self.hotkey.stop()
        self.tray.hide()
        self.dispose_projector()
        event.accept()
        QApplication.instance().quit()


class CommandServer(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        QLocalServer.removeServer(SERVER_NAME)  # caller holds the per-user instance lock
        if not self.server.listen(SERVER_NAME):
            raise RuntimeError(self.server.errorString())
        self.server.newConnection.connect(self.accept)
        self.clients = set()

    def accept(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            self.clients.add(socket)
            socket.readyRead.connect(lambda s=socket: self.read(s))
            socket.disconnected.connect(lambda s=socket: self.remove(s))
            # The socket as context cancels the timeout once the client is gone.
            QTimer.singleShot(2000, socket, socket.disconnectFromServer)
            if socket.bytesAvailable():
                self.read(socket)

    def remove(self, socket):
        self.clients.discard(socket)
        socket.deleteLater()

    def read(self, socket):
        if socket.bytesAvailable() > 256:
            socket.disconnectFromServer()
            return
        if not socket.canReadLine():
            return
        cmd = bytes(socket.readLine(256)).decode("ascii", errors="replace").strip()
        socket.write((json.dumps(self.window.command(cmd)) + "\n").encode())
        socket.flush()
        socket.disconnectFromServer()


def main(argv=None):
    parser = argparse.ArgumentParser(description="BeamHold – Beamer-Bild per Hotkey einfrieren")
    group = parser.add_mutually_exclusive_group()
    for cmd in COMMANDS:
        group.add_argument("--" + cmd, action="store_true")
    parser.add_argument("--demo", action="store_true", help="Mit synthetischem Testbild starten")
    parser.add_argument("--no-hotkey", action="store_true", help="Nur Desktop-Befehle/Buttons nutzen")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    command = next((c for c in COMMANDS if getattr(args, c)), None)
    QCoreApplication.setOrganizationName("BeamHold")
    QCoreApplication.setApplicationName("BeamHold")
    # Command invocations use no GUI and require no compositor connection.
    app = QCoreApplication(sys.argv[:1]) if command else QApplication(sys.argv[:1])
    if command:
        result = send_command(command)
        if result is None:
            result = {"ok": False, "error": "BeamHold läuft nicht. Zuerst die App starten."}
        if sys.stdout:
            print(json.dumps(result, ensure_ascii=False))
        return 0 if result["ok"] else 1
    QGuiApplication.setDesktopFileName(APP_ID)
    app.setWindowIcon(icon())
    app.setQuitOnLastWindowClosed(False)
    lockdir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation))
    instance_lock = QLockFile(str(lockdir / (SERVER_NAME + ".lock")))
    instance_lock.setStaleLockTime(0)
    if not instance_lock.tryLock(0):
        running = send_command("status")
        if running and running.get("ok") and running.get("version") != __version__:
            QMessageBox.warning(None, "Andere BeamHold-Version läuft",
                                f"Du hast BeamHold {__version__} geöffnet, aber eine andere Version läuft noch "
                                f"({running.get('version', 'alter Test-Build')}).\n\n"
                                "Bitte die laufende BeamHold-App beenden und diese Version erneut öffnen.")
        elif send_command("show") is None:
            QMessageBox.warning(None, "BeamHold", "Eine Instanz startet bereits oder antwortet nicht.")
        return 0
    window = MainWindow(args.no_hotkey)
    try:
        server = CommandServer(window)
    except RuntimeError as exc:
        QMessageBox.critical(window, "BeamHold", "Lokale Steuerung konnte nicht starten: " + str(exc))
        window.close()
        return 1
    window.show()
    if args.demo:
        QTimer.singleShot(300, window.start_demo)
    exit_code = app.exec()
    server.server.close()
    instance_lock.unlock()
    return exit_code
