"""Windows cursor capture and a small, input-transparent projection overlay.

Only the cursor bitmap is copied; video frames stay on the fast video path.
Other platforms retain their capture backend's cursor handling.
"""
import sys
from dataclasses import dataclass

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QCursor, QImage, QPainter
from PySide6.QtWidgets import QWidget


@dataclass
class CursorSample:
    position: QPoint
    image: QImage
    hotspot: QPoint


class WindowsCursor:
    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.ctypes = ctypes

        class CursorInfo(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("flags", w.DWORD),
                        ("hCursor", w.HANDLE), ("position", w.POINT)]

        class IconInfo(ctypes.Structure):
            _fields_ = [("isIcon", w.BOOL), ("xHotspot", w.DWORD),
                        ("yHotspot", w.DWORD), ("mask", w.HBITMAP),
                        ("color", w.HBITMAP)]

        class Bitmap(ctypes.Structure):
            _fields_ = [("kind", w.LONG), ("width", w.LONG), ("height", w.LONG),
                        ("stride", w.LONG), ("planes", w.WORD), ("bits", w.WORD),
                        ("data", ctypes.c_void_p)]

        class DibHeader(ctypes.Structure):
            _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                        ("planes", w.WORD), ("bits", w.WORD), ("compression", w.DWORD),
                        ("imageSize", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                        ("used", w.DWORD), ("important", w.DWORD)]

        self.CursorInfo, self.IconInfo = CursorInfo, IconInfo
        self.Bitmap, self.DibHeader = Bitmap, DibHeader
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        self.user32.GetCursorInfo.argtypes = [ctypes.POINTER(CursorInfo)]
        self.user32.GetCursorInfo.restype = w.BOOL
        self.user32.GetIconInfo.argtypes = [w.HANDLE, ctypes.POINTER(IconInfo)]
        self.user32.GetIconInfo.restype = w.BOOL
        self.gdi32.DeleteObject.argtypes = [w.HANDLE]
        self.gdi32.DeleteObject.restype = w.BOOL
        self.gdi32.GetObjectW.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p]
        self.gdi32.CreateCompatibleDC.argtypes = [w.HDC]
        self.gdi32.CreateCompatibleDC.restype = w.HDC
        self.gdi32.DeleteDC.argtypes = [w.HDC]
        self.gdi32.CreateDIBSection.argtypes = [w.HDC, ctypes.POINTER(DibHeader), w.UINT,
                                               ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.DWORD]
        self.gdi32.CreateDIBSection.restype = w.HBITMAP
        self.gdi32.SelectObject.argtypes = [w.HDC, w.HANDLE]
        self.gdi32.SelectObject.restype = w.HANDLE
        self.user32.DrawIconEx.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int, w.HANDLE,
                                          ctypes.c_int, ctypes.c_int, w.UINT, w.HANDLE, w.UINT]
        self.user32.DrawIconEx.restype = w.BOOL
        self.cached_handle = None
        self.cached_image = QImage()
        self.cached_hotspot = QPoint()

    def draw_cursor(self, handle, shape):
        """Draw black/white passes to recover alpha for Windows cursor masks."""
        c, g = self.ctypes, self.gdi32
        bitmap = self.Bitmap()
        if not g.GetObjectW(shape.color or shape.mask, c.sizeof(bitmap), c.byref(bitmap)):
            return QImage()
        width, height = bitmap.width, bitmap.height // (1 if shape.color else 2)
        if not 0 < width <= 512 or not 0 < height <= 512:
            return QImage()
        header = self.DibHeader()
        header.size, header.width, header.height = c.sizeof(header), width, -height
        header.planes, header.bits = 1, 32
        dc = g.CreateCompatibleDC(None)
        if not dc:
            return QImage()
        pixels = c.c_void_p()
        dib = g.CreateDIBSection(dc, c.byref(header), 0, c.byref(pixels), None, 0)
        if not dib:
            g.DeleteDC(dc)
            return QImage()
        old = g.SelectObject(dc, dib)
        try:
            passes = []
            for background in (0, 255):
                c.memset(pixels, background, width * height * 4)
                if not self.user32.DrawIconEx(dc, 0, 0, handle, width, height, 0, None, 3):
                    return QImage()
                g.GdiFlush()
                passes.append(c.string_at(pixels, width * height * 4))
            dark, light = passes
            result = bytearray(dark)
            for i in range(0, len(result), 4):
                result[i + 3] = max(0, min(255, 255 - max(light[i + j] - dark[i + j] for j in range(3))))
            return QImage(bytes(result), width, height, width * 4,
                          QImage.Format.Format_ARGB32_Premultiplied).copy()
        finally:
            g.SelectObject(dc, old)
            g.DeleteObject(dib)
            g.DeleteDC(dc)

    def sample(self):
        info = self.CursorInfo()
        info.cbSize = self.ctypes.sizeof(info)
        if not self.user32.GetCursorInfo(self.ctypes.byref(info)) or not info.flags & 1:
            return None
        if info.hCursor == self.cached_handle and not self.cached_image.isNull():
            return CursorSample(QCursor.pos(), self.cached_image, self.cached_hotspot)
        shape = self.IconInfo()
        if not self.user32.GetIconInfo(info.hCursor, self.ctypes.byref(shape)):
            return None
        try:
            image = self.draw_cursor(info.hCursor, shape)
            if image.isNull():
                return None
            self.cached_handle, self.cached_image = info.hCursor, image
            self.cached_hotspot = QPoint(shape.xHotspot, shape.yHotspot)
            # QCursor.pos is in Qt logical coordinates, like QScreen.geometry.
            return CursorSample(QCursor.pos(), image, QPoint(shape.xHotspot, shape.yHotspot))
        finally:
            for bitmap in (shape.mask, shape.color):
                if bitmap:
                    self.gdi32.DeleteObject(bitmap)


def cursor_provider():
    return WindowsCursor() if sys.platform == "win32" else None


def cursor_rect(sample, source_rect, frame_size, output_rect):
    """Map logical desktop position and physical cursor pixels into letterboxing."""
    if not source_rect.contains(sample.position) or frame_size.isEmpty():
        return None
    scale = min(output_rect.width() / frame_size.width(),
                output_rect.height() / frame_size.height())
    width, height = frame_size.width() * scale, frame_size.height() * scale
    left = output_rect.x() + (output_rect.width() - width) / 2
    top = output_rect.y() + (output_rect.height() - height) / 2
    x = left + (sample.position.x() - source_rect.x()) * width / source_rect.width()
    y = top + (sample.position.y() - source_rect.y()) * height / source_rect.height()
    return (QRectF(x - sample.hotspot.x() * scale, y - sample.hotspot.y() * scale,
                   sample.image.width() * scale, sample.image.height() * scale),
            QRectF(left, top, width, height))


class CursorOverlay(QWidget):
    def __init__(self, owner):
        super().__init__(owner, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setWindowTitle("BeamHold · Mauszeiger")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setStyleSheet("background: transparent;")
        self.image = QImage()
        self.draw_rect = QRectF()

    def present(self, sample, source_screen, frame_size, output_rect, target_screen):
        mapped = cursor_rect(sample, source_screen.geometry(), frame_size, output_rect) if sample else None
        if mapped is None:
            self.hide()
            return
        full_rect, video_rect = mapped
        visible_rect = full_rect.intersected(video_rect).toAlignedRect()
        if visible_rect.isEmpty():
            self.hide()
            return
        self.image = sample.image
        self.draw_rect = full_rect.translated(-visible_rect.x(), -visible_rect.y())
        if self.windowHandle() is None:
            self.setScreen(target_screen)
            self.winId()
        self.windowHandle().setScreen(target_screen)
        self.setGeometry(visible_rect)
        self.windowHandle().setGeometry(visible_rect)
        self.update()
        if not self.isVisible():
            self.show()
            self.raise_()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.draw_rect, self.image)
