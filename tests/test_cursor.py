import os
import sys
import pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from types import SimpleNamespace
from PySide6.QtCore import QPoint, QRect, QSize
from PySide6.QtGui import QImage, QColor
from PySide6.QtMultimedia import QVideoFrame
from PySide6.QtWidgets import QApplication
from beamhold.cursor import CursorSample, cursor_rect, CursorCompositor
from beamhold.app import MainWindow


def sample(point, color="red"):
    image = QImage(32, 32, QImage.Format.Format_ARGB32)
    image.fill(QColor(color))
    return CursorSample(point, image, QPoint(4, 6))


def test_cursor_maps_mixed_dpi_and_hotspot():
    full, video = cursor_rect(sample(QPoint(768, 432)), QRect(0, 0, 1536, 864),
                              QSize(1920, 1080), QRect(1920, 0, 1920, 1080))
    assert full == QRect(2876, 534, 32, 32)
    assert video == QRect(1920, 0, 1920, 1080)


def test_cursor_letterbox_and_negative_monitor_origin():
    full, video = cursor_rect(sample(QPoint(-640, 512)), QRect(-1280, 0, 1280, 1024),
                              QSize(1280, 1024), QRect(0, 0, 1920, 1080))
    assert video.x() == 285
    assert full.x() + 4 * 1.0546875 == 960
    assert full.y() + 6 * 1.0546875 == 540
    assert cursor_rect(sample(QPoint(5, 5)), QRect(-1280, 0, 1280, 1024),
                       QSize(1280, 1024), QRect(0, 0, 1920, 1080)) is None


def test_cursor_pixels_freeze_resume_and_black_with_the_video():
    app = QApplication.instance() or QApplication([])
    window = MainWindow(no_hotkey=True)
    window.begin(demo=True)
    window.demo = False
    screen = app.primaryScreen()
    window.source_screen = window.target_screen = screen
    image = QImage(800, 800, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    current = [sample(screen.geometry().topLeft() + QPoint(100, 100))]
    window.cursor_reader = SimpleNamespace(sample=lambda: current[0])
    window.mailbox.put(QVideoFrame(image))
    window.on_frame()
    def output():
        return window.projector.video.videoSink().videoFrame().toImage()
    assert output().pixelColor(100, 100) == QColor("red")
    window.freeze()
    current[0] = sample(screen.geometry().topLeft() + QPoint(200, 200), "blue")
    image.fill(QColor("yellow"))
    window.mailbox.put(QVideoFrame(image))
    window.on_frame()
    window.update_cursor()
    assert output().pixelColor(100, 100) == QColor("red")
    assert output().pixelColor(200, 200) == QColor("white")
    window.live()
    assert output().pixelColor(100, 100) == QColor("yellow")
    assert output().pixelColor(200, 200) == QColor("blue")
    window.black()
    assert output().pixelColor(0, 0) == QColor("black")
    window.live()
    assert output().pixelColor(200, 200) == QColor("blue")
    window.stop()
    assert window.projector is None
    window.close()


def test_cursor_moves_on_static_frame_without_trails_or_mutating_input():
    image = QImage(800, 800, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    composer = CursorCompositor()
    composer.receive(QVideoFrame(image))
    source = QRect(0, 0, 800, 800)
    first = composer.compose(sample(QPoint(100, 100)), source).toImage()
    second = composer.compose(sample(QPoint(200, 200)), source).toImage()
    assert first.pixelColor(100, 100) == QColor("red")
    assert second.pixelColor(100, 100) == QColor("white")
    assert second.pixelColor(200, 200) == QColor("red")
    assert image.pixelColor(100, 100) == QColor("white")
    cleared = composer.compose(None, source).toImage()
    assert cleared.pixelColor(200, 200) == QColor("white")
    assert composer.compose(None, source) is None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows system cursor bitmaps")
@pytest.mark.parametrize("cursor_id", [32512, 32513, 32649])
def test_windows_arrow_text_and_hand_have_visible_pixels_and_transparency(cursor_id):
    from ctypes import wintypes
    from beamhold.cursor import WindowsCursor
    reader = WindowsCursor()
    reader.user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
    reader.user32.LoadCursorW.restype = wintypes.HANDLE
    handle = reader.user32.LoadCursorW(None, reader.ctypes.cast(cursor_id, wintypes.LPCWSTR))
    shape = reader.IconInfo()
    assert reader.user32.GetIconInfo(handle, reader.ctypes.byref(shape))
    try:
        image = reader.draw_cursor(handle, shape)
        assert not image.isNull()
        alpha = [image.pixelColor(x, y).alpha()
                 for y in range(image.height()) for x in range(image.width())]
        assert max(alpha) == 255
        assert min(alpha) == 0
    finally:
        for bitmap in (shape.mask, shape.color):
            if bitmap:
                reader.gdi32.DeleteObject(bitmap)


def test_x11_cursor_reads_shape_once_until_it_changes():
    from beamhold.cursor import X11Cursor
    app = QApplication.instance() or QApplication([])
    events, reads = [], []

    def shape(root):
        reads.append(root)
        return SimpleNamespace(width=2, height=1, xhot=1, yhot=0,
                               cursor_image=[0xFFFF0000, 0x00000000])

    reader = object.__new__(X11Cursor)
    reader.root = "root"
    reader.display = SimpleNamespace(pending_events=lambda: len(events),
                                     next_event=events.pop, xfixes_get_cursor_image=shape)
    reader.read_shape()
    first = reader.sample()
    assert first.image.pixelColor(0, 0) == QColor("red")
    assert first.image.pixelColor(1, 0).alpha() == 0
    assert first.hotspot == QPoint(1, 0)
    reader.sample()
    assert len(reads) == 1
    events.append("shape changed")
    reader.sample()
    assert len(reads) == 2
