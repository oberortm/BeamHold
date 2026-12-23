import ctypes
import os
import struct

import pytest
from PySide6.QtGui import QColor

from beamhold import pipewire as pw


def negotiated(video_format, width, height, wrap=False):
    values = [struct.pack("=I", video_format)]
    chosen = pw.choice(0, pw.ID, values) if wrap else pw.pod(pw.ID, values[0])
    return pw.pod_object(pw.FORMAT_OBJECT, pw.FORMAT, [
        (pw.MEDIA_TYPE, pw.pod(pw.ID, struct.pack("=I", 2))),
        (pw.VIDEO_FORMAT, chosen),
        (pw.VIDEO_SIZE, pw.pod(pw.RECTANGLE, struct.pack("=II", width, height)))])


@pytest.mark.parametrize("wrap", [False, True])
def test_reads_the_negotiated_format(wrap):
    assert pw.read_format(negotiated(12, 1920, 1080, wrap)) == (12, 1920, 1080)


def test_first_offer_is_the_default():
    # A desktop that accepts everything gets the first value of each choice.
    assert pw.read_format(pw.offered_formats()) == (next(iter(pw.IMAGE_FORMATS)), 1920, 1080)


def test_ignores_incomplete_formats():
    assert pw.read_format(pw.pod_object(pw.FORMAT_OBJECT, pw.FORMAT, [])) is None


def buffer(pixels, stride, size=None, flags=0):
    memory = ctypes.create_string_buffer(bytes(pixels), len(pixels))
    chunk = pw.Chunk(0, len(pixels) if size is None else size, stride, flags)
    data = pw.Data(type=2, maxsize=len(pixels), data=ctypes.addressof(memory), chunk=ctypes.pointer(chunk))
    result = pw.SpaBuffer(n_datas=1, datas=ctypes.pointer(data))
    result.keep = memory, chunk, data
    return result


def stream(video_format):
    result = pw.Stream.__new__(pw.Stream)
    result.format = video_format, 2, 2
    return result


@pytest.mark.parametrize("video_format,red", [(8, b"\0\0\xff\0"), (12, b"\0\0\xff\xff"),
                                              (7, b"\xff\0\0\0"), (11, b"\xff\0\0\xff")])
@pytest.mark.parametrize("padding", [0, 8])
def test_copies_pixels_in_every_offered_format(video_format, red, padding):
    row = b"\0\0\0\xff" + red + b"\x55" * padding
    image = stream(video_format).read(buffer(row * 2, len(row)))
    assert [image.pixelColor(x, y) == QColor("red") for y in (0, 1) for x in (0, 1)] == [False, True, False, True]


@pytest.mark.parametrize("bad", [{"size": 0}, {"flags": 1}, {"stride": 4}])
def test_skips_buffers_without_a_picture(bad):
    assert stream(8).read(buffer(bytes(16), **{"stride": 8, **bad})) is None


def test_never_reads_past_the_buffer():
    assert stream(8).read(buffer(bytes(12), 8)) is None


@pytest.mark.skipif(not hasattr(os, "memfd_create"), reason="memfd is Linux only")
def test_maps_shared_memory_that_pipewire_left_unmapped():
    """KWin 5 sends its frames like this."""
    content = b"\0\0\xff\0" * 4
    fd = os.memfd_create("frame")
    try:
        os.write(fd, bytes(64) + content)
        frame = buffer(content, 8)
        data = frame.datas[0]
        data.type, data.fd, data.mapoffset, data.data = 2, fd, 64, None
        assert stream(8).read(frame).pixelColor(1, 1) == QColor("red")
        data.type = 3  # DMA-BUF
        assert stream(8).read(frame) is None
    finally:
        os.close(fd)
