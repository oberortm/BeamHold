"""Wayland screen capture through the ScreenCast portal and libpipewire.

Qt's own Wayland capture always asks for a picture without the pointer. This one
asks the desktop to draw the pointer into the picture.
"""
import asyncio
import ctypes as c
import mmap
import os
import struct
import threading
from contextlib import contextmanager

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage
from PySide6.QtMultimedia import QVideoFrame

from .portal import Portal

# Values from spa/utils/type.h, spa/param/format.h and spa/param/buffers.h.
ID, INT, RECTANGLE, OBJECT, CHOICE = 3, 4, 10, 15, 19
FORMAT_OBJECT, BUFFERS_OBJECT = 0x40003, 0x40004
ENUM_FORMAT, FORMAT, BUFFERS = 3, 4, 5
MEM_FD = 2
MEDIA_TYPE, MEDIA_SUBTYPE, VIDEO_FORMAT, VIDEO_SIZE = 1, 2, 0x20001, 0x20003
RANGE, ENUM, FLAGS = 1, 3, 4
IMAGE_FORMATS = {8: QImage.Format.Format_RGB32, 12: QImage.Format.Format_RGB32,  # BGRx, BGRA
                 7: QImage.Format.Format_RGBX8888, 11: QImage.Format.Format_RGBX8888}  # RGBx, RGBA


def pod(kind, body):
    return struct.pack("=II", len(body), kind) + body + bytes(-len(body) % 8)


def choice(choice_kind, kind, values):
    size = len(values[0])
    return pod(CHOICE, struct.pack("=IIII", choice_kind, 0, size, kind) + b"".join(values))


def pod_object(kind, param, properties):
    body = struct.pack("=II", kind, param)
    return pod(OBJECT, body + b"".join(struct.pack("=II", key, 0) + value for key, value in properties))


def offered_formats():
    number = struct.Struct("=I").pack
    size = struct.Struct("=II").pack
    formats = list(IMAGE_FORMATS)
    # No frame rate on purpose: the desktop decides.
    return pod_object(FORMAT_OBJECT, ENUM_FORMAT, [
        (MEDIA_TYPE, pod(ID, number(2))),  # video
        (MEDIA_SUBTYPE, pod(ID, number(1))),  # raw
        (VIDEO_FORMAT, choice(ENUM, ID, [number(f) for f in formats[:1] + formats])),
        (VIDEO_SIZE, choice(RANGE, RECTANGLE, [size(1920, 1080), size(1, 1), size(16384, 16384)]))])


def shared_memory():
    kinds = struct.pack("=i", 1 << 1 | 1 << 2)  # MemPtr, MemFd: readable without a GPU
    return pod_object(BUFFERS_OBJECT, BUFFERS, [(6, choice(FLAGS, INT, [kinds, kinds]))])


def read_format(data):
    """Return (video format, width, height) of a negotiated format."""
    size, kind = struct.unpack_from("=II", data)
    if kind != OBJECT:
        return None
    found, offset, end = {}, 16, 8 + size
    while offset + 16 <= end:
        key, _, length, kind = struct.unpack_from("=IIII", data, offset)
        body = data[offset + 16:offset + 16 + length]
        offset += 16 + (length + 7) // 8 * 8
        if kind == CHOICE:  # the first value is the chosen one
            kind, body = struct.unpack_from("=I", body, 12)[0], body[16:]
        if kind in (ID, RECTANGLE):
            found[key] = struct.unpack_from("=I" if kind == ID else "=II", body)
    if VIDEO_FORMAT not in found or VIDEO_SIZE not in found:
        return None
    return found[VIDEO_FORMAT] + found[VIDEO_SIZE]


class Chunk(c.Structure):
    _fields_ = [("offset", c.c_uint32), ("size", c.c_uint32), ("stride", c.c_int32), ("flags", c.c_int32)]


class Data(c.Structure):
    _fields_ = [("type", c.c_uint32), ("flags", c.c_uint32), ("fd", c.c_int64), ("mapoffset", c.c_uint32),
                ("maxsize", c.c_uint32), ("data", c.c_void_p), ("chunk", c.POINTER(Chunk))]


class SpaBuffer(c.Structure):
    _fields_ = [("n_metas", c.c_uint32), ("n_datas", c.c_uint32), ("metas", c.c_void_p), ("datas", c.POINTER(Data))]


class Buffer(c.Structure):
    _fields_ = [("buffer", c.POINTER(SpaBuffer))]


@contextmanager
def mapped(data):
    """Give access to a buffer's bytes, or None if they can't be read."""
    if data.data:
        yield memoryview((c.c_ubyte * data.maxsize).from_address(data.data)).cast("B")
    elif data.type == MEM_FD and data.fd >= 0:
        # KWin 5 does not mark its shared memory as mappable, so PipeWire leaves it unmapped.
        with mmap.mmap(data.fd, data.mapoffset + data.maxsize, access=mmap.ACCESS_READ) as memory:
            with memoryview(memory) as view, view[data.mapoffset:] as part:
                yield part
    else:
        yield None


StateChanged = c.CFUNCTYPE(None, c.c_void_p, c.c_int, c.c_int, c.c_char_p)
ParamChanged = c.CFUNCTYPE(None, c.c_void_p, c.c_uint32, c.c_void_p)
Process = c.CFUNCTYPE(None, c.c_void_p)


class Events(c.Structure):
    _fields_ = [("version", c.c_uint32), ("destroy", c.c_void_p), ("state_changed", StateChanged),
                ("control_info", c.c_void_p), ("io_changed", c.c_void_p), ("param_changed", ParamChanged),
                ("add_buffer", c.c_void_p), ("remove_buffer", c.c_void_p), ("process", Process),
                ("drained", c.c_void_p), ("command", c.c_void_p), ("trigger_done", c.c_void_p)]


def load_library():
    lib = c.CDLL("libpipewire-0.3.so.0")
    pointer, text = c.c_void_p, c.c_char_p
    for name, result, arguments in (
            ("pw_init", None, [pointer, pointer]),
            ("pw_thread_loop_new", pointer, [text, pointer]),
            ("pw_thread_loop_get_loop", pointer, [pointer]),
            ("pw_thread_loop_start", c.c_int, [pointer]),
            ("pw_thread_loop_stop", None, [pointer]),
            ("pw_thread_loop_lock", None, [pointer]),
            ("pw_thread_loop_unlock", None, [pointer]),
            ("pw_thread_loop_destroy", None, [pointer]),
            ("pw_context_new", pointer, [pointer, pointer, c.c_size_t]),
            ("pw_context_connect_fd", pointer, [pointer, c.c_int, pointer, c.c_size_t]),
            ("pw_context_destroy", None, [pointer]),
            ("pw_core_disconnect", c.c_int, [pointer]),
            ("pw_properties_new_string", pointer, [text]),
            ("pw_stream_new", pointer, [pointer, text, pointer]),
            ("pw_stream_add_listener", None, [pointer, pointer, pointer, pointer]),
            ("pw_stream_connect", c.c_int, [pointer, c.c_int, c.c_uint32, c.c_int, pointer, c.c_uint32]),
            ("pw_stream_update_params", c.c_int, [pointer, pointer, c.c_uint32]),
            ("pw_stream_dequeue_buffer", c.POINTER(Buffer), [pointer]),
            ("pw_stream_queue_buffer", c.c_int, [pointer, c.POINTER(Buffer)]),
            ("pw_stream_destroy", None, [pointer])):
        function = getattr(lib, name)
        function.restype, function.argtypes = result, arguments
    lib.pw_init(None, None)
    return lib


class Stream:
    """One video stream. Callbacks run on PipeWire's own thread."""
    def __init__(self, lib, fd, node, on_frame, on_error):
        self.lib, self.on_frame, self.on_error = lib, on_frame, on_error
        self.format = None
        self.loop = self.context = self.core = self.stream = None
        self.hook = c.create_string_buffer(64)  # struct spa_hook
        self.events = Events(version=2, state_changed=StateChanged(self.state_changed),
                             param_changed=ParamChanged(self.param_changed), process=Process(self.process))
        try:
            self.loop = lib.pw_thread_loop_new(b"beamhold", None)
            self.context = self.loop and lib.pw_context_new(lib.pw_thread_loop_get_loop(self.loop), None, 0)
            if not self.context:
                raise RuntimeError("PipeWire konnte nicht gestartet werden.")
            # Takes ownership of the descriptor.
            fd, remote = None, fd
            self.core = lib.pw_context_connect_fd(self.context, remote, None, 0)
            if not self.core:
                raise RuntimeError("Verbindung zu PipeWire fehlgeschlagen.")
            properties = lib.pw_properties_new_string(b"media.type=Video media.category=Capture media.role=Screen")
            self.stream = lib.pw_stream_new(self.core, b"BeamHold", properties)
            if not self.stream:
                raise RuntimeError("PipeWire-Aufnahme konnte nicht angelegt werden.")
            lib.pw_stream_add_listener(self.stream, self.hook, c.byref(self.events), None)
            with_buffers = 1 | 4  # AUTOCONNECT, MAP_BUFFERS
            if lib.pw_stream_connect(self.stream, 0, node, with_buffers, *self.params(offered_formats())) < 0:
                raise RuntimeError("PipeWire-Aufnahme konnte nicht verbunden werden.")
            if lib.pw_thread_loop_start(self.loop) < 0:
                raise RuntimeError("PipeWire konnte nicht gestartet werden.")
        except Exception:
            if fd is not None:
                os.close(fd)
            self.close()
            raise

    def params(self, data):
        # The library copies the pod before the call returns.
        self.pod = c.create_string_buffer(data, len(data))
        self.pods = (c.c_void_p * 1)(c.addressof(self.pod))
        return self.pods, 1

    def state_changed(self, _data, _old, state, error):
        if state == -1:
            self.on_error((error or b"").decode(errors="replace"))

    def param_changed(self, _data, param, address):
        if param != FORMAT or not address:
            return
        size = struct.unpack("=I", c.string_at(address, 4))[0]
        self.format = read_format(c.string_at(address, 8 + size))
        self.lib.pw_stream_update_params(self.stream, *self.params(shared_memory()))

    def process(self, _data):
        newest = None
        while buffer := self.lib.pw_stream_dequeue_buffer(self.stream):
            if newest:
                self.lib.pw_stream_queue_buffer(self.stream, newest)
            newest = buffer
        if not newest:
            return
        try:
            image = self.read(newest.contents.buffer.contents)
        finally:
            self.lib.pw_stream_queue_buffer(self.stream, newest)
        if image is not None:
            self.on_frame(QVideoFrame(image))

    def read(self, buffer):
        if not self.format or not buffer.n_datas:
            return None
        data = buffer.datas[0]
        kind, width, height = self.format
        chunk = data.chunk.contents
        stride = chunk.stride or width * 4
        length = stride * (height - 1) + width * 4
        # Size 0 or the corrupted flag mark buffers without a picture.
        if (not chunk.size or chunk.flags & 1 or kind not in IMAGE_FORMATS or stride < width * 4
                or chunk.offset + length > data.maxsize):
            return None
        image = QImage(width, height, IMAGE_FORMATS[kind])
        with mapped(data) as source:
            if source is None:
                return None
            target, line = image.bits(), image.bytesPerLine()
            if stride == line:
                target[:length] = source[chunk.offset:chunk.offset + length]
            else:
                for row in range(height):
                    start = chunk.offset + row * stride
                    target[row * line:row * line + width * 4] = source[start:start + width * 4]
        return image

    def close(self):
        if self.loop:
            self.lib.pw_thread_loop_stop(self.loop)
        if self.stream:
            self.lib.pw_stream_destroy(self.stream)
        if self.core:
            self.lib.pw_core_disconnect(self.core)
        if self.context:
            self.lib.pw_context_destroy(self.context)
        if self.loop:
            self.lib.pw_thread_loop_destroy(self.loop)
        self.loop = self.context = self.core = self.stream = None


class WaylandCapture(QObject):
    failed = Signal(str)

    def __init__(self, on_frame, parent=None):
        """Raises OSError or ImportError if PipeWire or D-Bus support is missing."""
        super().__init__(parent)
        import dbus_next  # noqa: F401
        self.lib = load_library()
        self.on_frame = on_frame
        self.cursor = False
        self.cancel = threading.Event()
        self.worker = threading.Thread(target=self.run, daemon=True, name="BeamHold-capture")

    def start(self):
        self.worker.start()

    def stop(self):
        self.cancel.set()
        self.worker.join(timeout=2)

    def report(self, message):
        if not self.cancel.is_set():
            self.failed.emit(message)

    def run(self):
        try:
            asyncio.run(self.capture())
        except Exception as exc:
            self.report(str(exc) or type(exc).__name__)

    def frame(self, frame):
        if not self.cancel.is_set():
            self.on_frame(frame)

    async def capture(self):
        from dbus_next import Variant
        aborted = "Bildschirmfreigabe abgebrochen oder abgelehnt."
        portal = Portal("org.freedesktop.portal.ScreenCast", self.cancel)
        stream = None
        try:
            await portal.connect()
            modes = (await portal.call("Get", "ss", [portal.interface, "AvailableCursorModes"],
                                       interface="org.freedesktop.DBus.Properties"))[0].value
            self.cursor = bool(modes & 2)
            await portal.create_session("beamhold_capture", aborted)
            options = {"types": Variant("u", 1), "multiple": Variant("b", False)}  # whole screens only
            if self.cursor:
                options["cursor_mode"] = Variant("u", 2)  # drawn into the picture
            await portal.request("SelectSources", "oa{sv}", [portal.session], options, 15, aborted)
            result = await portal.request("Start", "osa{sv}", [portal.session, ""], {}, 3600, aborted)
            node = result["streams"].value[0][0]
            reply = await portal.message("OpenPipeWireRemote", "oa{sv}", [portal.session, {}])
            stream = Stream(self.lib, reply.unix_fds[reply.body[0]], node, self.frame, self.report)
            await portal.wait()
            if portal.closed:
                self.report("Die Bildschirmfreigabe wurde beendet.")
        finally:
            if stream:
                stream.close()
            await portal.close()
