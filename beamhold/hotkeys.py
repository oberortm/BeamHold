"""Native global keys. No keyboard hook, key logging or root permissions.

Windows: RegisterHotKey. X11: passive XGrabKey on the root window.
Wayland: KDE, GNOME and Hyprland get a native binding, others use the XDG GlobalShortcuts portal.
"""
import asyncio
import os
import select
import sys
import threading
import time

from PySide6.QtCore import QObject, Signal

from .desktop_keys import GnomeKey, HyprlandKey, KdeKey, on_gnome, on_hyprland, on_kde
from .portal import APP_ID, Portal


def parse_shortcut(text):
    parts = text.split("+")
    allowed = {"Ctrl", "Alt", "Shift", "Meta"}
    if not parts or any(p not in allowed for p in parts[:-1]):
        raise ValueError("Nutze Strg, Alt, Umschalt oder Meta plus einen Buchstaben, eine Zahl oder F1–F12.")
    key = parts[-1].upper()
    valid = (len(key) == 1 and key.isascii() and key.isalnum()) or key in [f"F{i}" for i in range(1, 13)]
    if not valid or (len(key) == 1 and not any(p in parts[:-1] for p in ("Ctrl", "Alt", "Meta"))):
        raise ValueError("Nutze z. B. Strg+Alt+F, Strg+Umschalt+P oder F8.")
    return set(parts[:-1]), key


def portal_trigger(text):
    mods, key = parse_shortcut(text)
    prefix = [out for src, out in (("Ctrl", "CTRL"), ("Alt", "ALT"), ("Shift", "SHIFT"), ("Meta", "LOGO")) if src in mods]
    return "+".join(prefix + [key.lower() if len(key) == 1 else key])


class HotkeyService(QObject):
    triggered = Signal()
    status = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        self.cancel = None
        self.generation = 0
        self.last_trigger = 0.0

    def start(self, sequence, wayland=False):
        self.stop()
        parse_shortcut(sequence)
        self.generation += 1
        gen = self.generation
        cancel = self.cancel = threading.Event()

        def report(ok, message):
            if gen == self.generation and not cancel.is_set():
                self.status.emit(ok, message)

        def fire():
            now = time.monotonic()
            if gen == self.generation and not cancel.is_set() and now - self.last_trigger > 0.25:
                self.last_trigger = now
                self.triggered.emit()

        def run():
            try:
                if sys.platform == "win32":
                    windows_key(sequence, cancel, fire, report)
                elif sys.platform.startswith("linux") and wayland:
                    asyncio.run((kde_key if on_kde() else portal_key)(sequence, cancel, fire, report))
                elif sys.platform.startswith("linux"):
                    x11_key(sequence, cancel, fire, report)
                else:
                    report(False, "Auf diesem System bitte einen Desktop-Shortcut für beamhold --toggle einrichten.")
            except Exception as exc:
                report(False, f"Globaler Shortcut nicht verfügbar: {exc}. Desktop-Befehl: beamhold --toggle")

        self.worker = threading.Thread(target=run, daemon=True, name="BeamHold-hotkey")
        self.worker.start()

    def stop(self):
        self.generation += 1
        if self.cancel:
            self.cancel.set()
        if self.worker:
            self.worker.join(timeout=5)  # a desktop binding is removed here
        self.worker = None


def windows_key(sequence, cancel, fire, report):
    import ctypes
    from ctypes import wintypes
    mods, key = parse_shortcut(sequence)
    mask = 0x4000  # MOD_NOREPEAT
    for name, value in (("Alt", 1), ("Ctrl", 2), ("Shift", 4), ("Meta", 8)):
        if name in mods:
            mask |= value
    vk = 0x70 + int(key[1:]) - 1 if key.startswith("F") and len(key) > 1 else ord(key)
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
    if not user32.RegisterHotKey(None, 1, mask, vk):
        raise RuntimeError("Tastenkombination bereits belegt oder vom System reserviert")
    try:
        report(True, f"Global aktiv · {sequence}")
        msg = wintypes.MSG()
        while not cancel.wait(0.005):
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == 0x0312 and msg.wParam == 1:
                    fire()
    finally:
        user32.UnregisterHotKey(None, 1)


def x11_key(sequence, cancel, fire, report):
    from Xlib import X, XK, display, error
    mods, key = parse_shortcut(sequence)
    d = display.Display()
    root = d.screen().root
    mask = sum(v for k, v in (("Ctrl", X.ControlMask), ("Alt", X.Mod1Mask), ("Shift", X.ShiftMask), ("Meta", X.Mod4Mask)) if k in mods)
    code = d.keysym_to_keycode(XK.string_to_keysym(key.lower() if len(key) == 1 else key))
    if not code:
        d.close()
        raise RuntimeError("Taste ist im aktuellen Tastaturlayout nicht vorhanden")
    num = d.keysym_to_keycode(XK.string_to_keysym("Num_Lock"))
    num_mask = 0
    for i, codes in enumerate(d.get_modifier_mapping()):
        if num and num in codes:
            num_mask |= 1 << i
    lock_masks = set((0, X.LockMask, num_mask, X.LockMask | num_mask))
    errors = []
    try:
        for lock in lock_masks:
            root.grab_key(code, mask | lock, False, X.GrabModeAsync, X.GrabModeAsync, onerror=lambda err, req: errors.append(err))
        d.sync()
        if errors:
            raise RuntimeError("Tastenkombination bereits belegt")
        report(True, f"Global aktiv (X11) · {sequence}")
        down = False
        while not cancel.is_set():
            if not d.pending_events():
                select.select([d.fileno()], [], [], 0.05)
            while d.pending_events():
                event = d.next_event()
                if event.type == X.KeyPress and event.detail == code:
                    if not down:
                        fire()
                    down = True
                elif event.type == X.KeyRelease and event.detail == code:
                    # Legacy X11 autorepeat emits release/press with identical time.
                    if d.pending_events():
                        following = d.next_event()
                        if following.type == X.KeyPress and following.detail == code and following.time == event.time:
                            continue
                        if following.type == X.KeyPress and following.detail == code:
                            fire()
                            down = True
                            continue
                    down = False
    finally:
        for lock in lock_masks:
            root.ungrab_key(code, mask | lock)
        d.sync()
        d.close()


async def kde_key(sequence, cancel, fire, report):
    from dbus_next.aio import MessageBus
    bus = await MessageBus().connect()
    try:
        key = KdeKey(bus, fire)
        await key.add(*parse_shortcut(sequence))
        report(True, "Global aktiv (KDE) · " + sequence)
        while not cancel.is_set():
            await asyncio.sleep(0.05)
        await key.remove()
    finally:
        bus.disconnect()


async def portal_key(sequence, cancel, fire, report):
    from dbus_next import Variant
    aborted = "Shortcut-Freigabe abgebrochen oder abgelehnt"
    portal = Portal("org.freedesktop.portal.GlobalShortcuts", cancel)

    def activated(message):
        if message.interface == portal.interface and message.member == "Activated" and message.body[:2] == [portal.session, "toggle"]:
            fire()

    portal.on_signal = activated
    key = None
    try:
        await portal.connect()
        try:
            await portal.call("Get", "ss", [portal.interface, "version"], interface="org.freedesktop.DBus.Properties")
        except RuntimeError:
            if not on_gnome():
                raise RuntimeError("Dieser Desktop bietet keine globalen Shortcuts für Apps an") from None
            key = GnomeKey(*parse_shortcut(sequence))
            report(True, "Global aktiv (GNOME) · " + sequence)
            await portal.wait()
            return
        report(False, "Shortcut im Desktop-Dialog freigeben …")
        await portal.create_session("beamhold", aborted)
        shortcut = ["toggle", {"description": Variant("s", "BeamHold: Standbild / Live"),
                               "preferred_trigger": Variant("s", portal_trigger(sequence))}]
        result = await portal.request("BindShortcuts", "oa(sa{sv})sa{sv}", [portal.session, [shortcut], ""], {}, 120, aborted)
        shortcuts = result.get("shortcuts")
        toggle = next((item for item in (shortcuts.value if shortcuts else []) if item[0] == "toggle"), None)
        if not toggle:
            raise RuntimeError("Desktop hat noch keine Taste zugewiesen. In den Systemeinstellungen festlegen und hier erneut übernehmen")
        description = toggle[1].get("trigger_description")
        if on_hyprland():
            key = HyprlandKey(*parse_shortcut(sequence))
        report(True, "Global aktiv (Wayland) · " + (description.value if description else sequence))
        await portal.wait()
        if portal.closed:
            report(False, "Shortcut-Freigabe wurde beendet. Shortcut erneut übernehmen.")
    finally:
        if key:
            key.remove()
        await portal.close()
