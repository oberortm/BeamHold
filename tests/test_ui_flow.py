import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor, QImage
from PySide6.QtMultimedia import QVideoFrame
from beamhold.app import MainWindow, Projector
from beamhold.model import Mode


def solid(color):
    image = QImage(80, 45, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    return QVideoFrame(image)


def color_of(window):
    return window.projector.video.videoSink().videoFrame().toImage().pixelColor(0, 0)


def test_output_keeps_actual_pixels_while_capture_changes_and_error_goes_black():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.begin(demo=True)
    window.mailbox.put(solid('red'))
    window.on_frame()
    assert color_of(window) == QColor('red')
    window.freeze()
    assert window.state.mode == Mode.FROZEN
    window.mailbox.put(solid('blue'))
    window.on_frame()
    assert color_of(window) == QColor('red')
    window.live()
    assert color_of(window) == QColor('blue')
    window.fail('Test capture lost')
    assert color_of(window) == QColor('black')
    window.mailbox.put(solid('yellow'))
    window.on_frame()
    window.toggle()
    assert color_of(window) == QColor('black')
    assert window.state.mode == Mode.ERROR
    window.close()


def test_single_display_cannot_be_selected_as_both_source_and_projector():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.source_combo.setCurrentIndex(0)
    window.target_combo.setCurrentIndex(0)
    window.start_capture()
    assert window.capture is None
    assert window.projector is None
    assert window.state.mode == Mode.STOPPED
    assert window.failure
    window.close()


def test_real_output_waits_for_frame_and_stop_removes_window(monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.cursor_reader = None  # This test isolates output placement, not capture.
    window.begin()
    projector = window.projector
    assert not projector.isVisible()
    seen = []
    monkeypatch.setattr(projector, "show_on", lambda *args: seen.append(color_of(window)))
    window.mailbox.put(solid("red"))
    window.on_frame()
    assert seen == [QColor("red")]  # First reveal already has a real frame.
    window.stop()
    assert window.projector is None
    assert not projector.isVisible()
    window.close()


def test_projector_refuses_to_cover_source_screen():
    app = QApplication.instance() or QApplication([])
    projector = Projector()
    messages = []
    projector.placement_failed.connect(messages.append)
    screen = app.primaryScreen()
    projector.show_on(screen, screen)
    assert messages
    assert not projector.isVisible()
    projector.close()


def test_placement_failure_closes_output_instead_of_blacking_laptop():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.begin(demo=True)
    projector = window.projector
    window.output_misplaced("Wrong monitor")
    assert window.state.mode == Mode.ERROR
    assert window.projector is None
    assert not projector.isVisible()
    window.close()


def test_hotplug_chooses_new_monitor_not_previous_single_display(monkeypatch):
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication

    class Screen:
        def __init__(self, name, x):
            self._name = name
            self._rect = QRect(x, 0, 1920, 1080)

        def name(self):
            return self._name

        def geometry(self):
            return self._rect

        def size(self):
            return self._rect.size()

    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    laptop, monitor = Screen("Laptop", 0), Screen("HDMI", 1920)
    monkeypatch.setattr(QGuiApplication, "screens", lambda: [laptop])
    monkeypatch.setattr(QGuiApplication, "primaryScreen", lambda: laptop)
    window.refresh_screens()
    monkeypatch.setattr(QGuiApplication, "screens", lambda: [laptop, monitor])
    window.refresh_screens()
    assert window.source_combo.currentData() is laptop
    assert window.target_combo.currentData() is monitor
    window.close()


def test_reversed_selection_cannot_cover_controller_screen(monkeypatch):
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication
    from types import SimpleNamespace
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    laptop = window.screen()
    monitor = SimpleNamespace(geometry=lambda: QRect(10000, 0, 800, 600))
    monkeypatch.setattr(QGuiApplication, "screens", lambda: [laptop, monitor])
    window.source_combo.clear()
    window.source_combo.addItem("external", monitor)
    window.target_combo.clear()
    window.target_combo.addItem("laptop", laptop)
    window.start_capture()
    assert window.capture is None
    assert window.projector is None
    assert "Bedienbildschirm" in window.failure
    window.close()


def test_x11_output_is_not_managed_by_the_window_manager(monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    app = QApplication.instance() or QApplication([])
    bypass = Qt.WindowType.BypassWindowManagerHint
    assert not Projector().windowFlags() & bypass
    monkeypatch.setattr(QGuiApplication, "platformName", lambda: "xcb")
    assert Projector().windowFlags() & bypass
    assert not Projector(demo=True).windowFlags() & bypass


def test_wayland_capture_leaves_the_frame_rate_to_the_desktop(monkeypatch):
    from PySide6.QtCore import QObject, QRect, Signal
    from PySide6.QtGui import QGuiApplication
    from types import SimpleNamespace
    from beamhold import app as module
    rates = []

    class Capture(QObject):
        errorOccurred = Signal(object, str)
        setScreen = start = stop = lambda self, *_: None

        def setMaximumFrameRate(self, rate):
            rates.append(rate)

    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    laptop = window.screen()
    beamer = SimpleNamespace(geometry=lambda: QRect(10000, 0, 800, 600))
    monkeypatch.setattr(QGuiApplication, "screens", lambda: [laptop, beamer])
    monkeypatch.setattr(module, "QScreenCapture", Capture)
    monkeypatch.setattr(module, "QMediaCaptureSession", lambda parent: SimpleNamespace(
        setScreenCapture=lambda c: None, setVideoSink=lambda s: None, deleteLater=lambda: None))
    window.target_combo.clear()
    window.target_combo.addItem("beamer", beamer)
    for wayland, expected in ((True, []), (False, [60.0])):
        window.wayland = wayland
        window.start_capture()
        assert window.state.mode == Mode.STARTING
        assert rates == expected
        window.stop()
    window.close()


def test_window_shows_held_picture_and_state():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    assert window.off_option.isChecked()
    assert not window.freeze_option.isEnabled() and not window.black_option.isEnabled()
    window.begin(demo=True)
    window.mailbox.put(solid('red'))
    window.on_frame()
    assert window.live_option.isChecked()
    assert window.output_view.picture is None  # Never a live thumbnail.
    window.freeze_option.click()
    window.mailbox.put(solid('blue'))
    window.on_frame()
    assert window.state.mode == Mode.FROZEN
    assert window.output_view.picture.pixelColor(0, 0) == QColor('red')
    window.black_option.click()
    assert window.state.mode == Mode.BLACK and color_of(window) == QColor('black')
    window.freeze_option.click()
    assert window.state.mode == Mode.FROZEN and color_of(window) == QColor('blue')
    window.live_option.click()
    assert window.state.mode == Mode.LIVE
    window.fail('Test')  # The output window stays open in black.
    assert window.black_option.isChecked()
    window.off_option.click()
    assert window.projector is None and window.off_option.isChecked() and not window.failure
    window.close()


def test_live_without_projector_returns_to_off_and_says_why():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.live_option.click()
    assert window.off_option.isChecked()
    assert window.output_view.message == window.failure != ""
    window.close()


def test_choosing_the_other_display_swaps_them():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    for choice in (window.source_combo, window.target_combo):
        choice.clear()
        choice.addItem("laptop", "laptop")
        choice.addItem("beamer", "beamer")
    window.target_combo.setCurrentIndex(1)
    window.source_combo.options[1].click()
    assert window.source_combo.currentData() == "beamer"
    assert window.target_combo.currentData() == "laptop"
    window.close()


def test_shortcut_is_only_shown_when_registered_and_cancel_keeps_it(monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    stored = {}
    monkeypatch.setattr(window.settings, "value", lambda key, default: stored.get(key, default))
    monkeypatch.setattr(window.settings, "setValue", stored.__setitem__)
    started = []
    monkeypatch.setattr(window.hotkey, "start", lambda text, wayland: started.append(text))
    window.show()
    window.open_settings()
    window.hotkey_status(True, "Global aktiv · Ctrl+Alt+F")
    assert window.freeze_option.value and window.key_status.isHidden()
    window.open_key_sheet()
    window.key_edit.setKeySequence("Ctrl+Alt+P")
    window.key_sheet.cancel.click()
    assert not started and not stored
    window.open_key_sheet()
    window.key_edit.setKeySequence("P")
    window.key_sheet.save.click()
    assert window.key_sheet.isVisible() and window.key_sheet.problem.text() and not started
    window.key_edit.setKeySequence("Ctrl+Alt+P")
    window.key_sheet.save.click()
    assert started == ["Ctrl+Alt+P"] and not window.key_sheet.isVisible()
    window.hotkey_status(False, "Tastenkombination bereits belegt")
    assert not window.freeze_option.value and not window.key_status.isHidden()
    window.close()


def test_arrow_keys_move_without_changing_the_output():
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.show()
    window.activateWindow()
    window.begin(demo=True)
    window.mailbox.put(solid('red'))
    window.on_frame()
    window.freeze()
    window.freeze_option.setFocus()
    QTest.keyClick(window.freeze_option, Qt.Key.Key_Up)
    assert window.state.mode == Mode.FROZEN
    QTest.keyClick(window.live_option, Qt.Key.Key_Return)
    assert window.state.mode == Mode.LIVE
    window.close()
