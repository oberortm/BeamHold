import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QColor
from PySide6.QtMultimedia import QVideoFrame
from beamhold.app import FrameMailbox, MainWindow


def frame(color):
    image = QImage(32, 18, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    return QVideoFrame(image)


def test_mailbox_drops_backlog_and_freeze_owns_its_pixels():
    app = QApplication.instance() or QApplication([])
    mailbox = FrameMailbox()
    signals = []
    mailbox.ready.connect(lambda: signals.append(1))
    mailbox.put(frame("red"))
    mailbox.put(frame("green"))
    mailbox.put(frame("blue"))
    assert len(signals) == 1
    latest = mailbox.take()
    assert latest.toImage().pixelColor(0, 0) == QColor("blue")
    frozen = MainWindow.snapshot(latest)
    mailbox.put(frame("yellow"))
    assert len(signals) == 2
    assert frozen.toImage().pixelColor(0, 0) == QColor("blue")
    assert mailbox.take().toImage().pixelColor(0, 0) == QColor("yellow")
