"""Small, toolkit-independent projection state machine.

Frames are opaque values here. Only the GUI thread owns this object.
"""
from enum import Enum


class Mode(str, Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    LIVE = "live"
    FROZEN = "frozen"
    BLACK = "black"
    ERROR = "error"


class ProjectionState:
    def __init__(self):
        self.mode = Mode.STOPPED
        self.latest = None
        self.presented = None

    def start(self):
        self.latest = self.presented = None
        self.mode = Mode.STARTING

    def receive(self, frame):
        if self.mode in (Mode.STOPPED, Mode.ERROR):
            return None
        self.latest = frame
        if self.mode == Mode.STARTING:
            self.mode = Mode.LIVE
        if self.mode == Mode.LIVE:
            self.presented = frame
            return frame
        return None

    def freeze(self, snapshot):
        if self.mode != Mode.LIVE or self.presented is None:
            return False
        # Snapshot must own its pixels, independent of reusable capture buffers.
        self.presented = snapshot(self.presented)
        self.mode = Mode.FROZEN
        return True

    def live(self):
        if self.mode not in (Mode.FROZEN, Mode.BLACK) or self.latest is None:
            return None
        self.mode = Mode.LIVE
        self.presented = self.latest
        return self.presented

    def black(self):
        if self.mode in (Mode.STOPPED, Mode.ERROR):
            return False
        self.mode = Mode.BLACK
        self.presented = None
        return True

    def stop(self, error=False):
        self.mode = Mode.ERROR if error else Mode.STOPPED
        self.latest = self.presented = None
