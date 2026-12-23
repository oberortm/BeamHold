"""Operates the built app on a Windows machine with two displays and compares real screen pixels."""
import ctypes
import json
import subprocess
import sys
import time
import winreg
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFontInfo, QGuiApplication, QPainter
from PySide6.QtWidgets import QApplication, QWidget

from beamhold import theme

EXE = str(Path(sys.argv[1]).resolve())
SHOTS = Path("shots")
SHOTS.mkdir(exist_ok=True)
user32 = ctypes.windll.user32
app = QApplication([])
failed = []


class Picture(QWidget):
    """A picture on the laptop screen that the projector has to show."""
    color = QColor("#c03030")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.color)
        painter.fillRect(QRect(0, 0, self.width() // 3, self.height() // 3), QColor("white"))


def wait(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def send(command):
    out = subprocess.run([EXE, "--" + command], capture_output=True, timeout=20).stdout
    return json.loads(out.decode("mbcs")) if out.strip() else {}


def keys(*codes):
    for code in codes:
        user32.keybd_event(code, 0, 0, 0)
    for code in reversed(codes):
        user32.keybd_event(code, 0, 2, 0)
    wait(0.4)


def shot(name):
    images = [screen.grabWindow(0).toImage() for screen in QGuiApplication.screens()]
    for i, image in enumerate(images):
        image.save(str(SHOTS / f"{name}-{i + 1}.png"))
    return images


def check(name, ok, detail=""):
    print(("ok      " if ok else "FEHLER  ") + name, detail, flush=True)
    if not ok:
        failed.append(name)


def near(color, wanted):
    return all(abs(a - b) < 30 for a, b in zip(color.getRgb()[:3], QColor(wanted).getRgb()[:3]))


def projector(name):
    """The colour at the lower right of the projected picture."""
    image = shot(name)[target_index]
    return image.pixelColor(int(image.width() * .6), int(image.height() * .5))


def focus(title):
    window = user32.FindWindowW(None, title)
    keys(0x12)  # Alt lets another process take the foreground
    user32.SetForegroundWindow(window)
    wait(0.5)
    return window


screens = QGuiApplication.screens()
for screen in screens:
    print(screen.name(), screen.geometry(), screen.devicePixelRatio(), screen.model())
if len(screens) < 2:
    sys.exit("Der zweite Monitor fehlt.")
theme.prepare(app)
for step in theme.TYPE:
    info = QFontInfo(theme.font(step))
    check(f"Schrift {step}", info.family().startswith("Geist"), info.family())
primary = QGuiApplication.primaryScreen()
source = primary.geometry()

picture = Picture()
picture.setWindowFlags(Qt.WindowType.FramelessWindowHint)
picture.setGeometry(source)
picture.show()
ticker = QTimer(interval=50, timeout=picture.update)
ticker.start()
wait(1)

process = subprocess.Popen([EXE])
wait(8)
state = send("status")
print(json.dumps(state, ensure_ascii=False))
check("App läuft", state.get("ok") is True)
check("Tastenkürzel registriert", "registriert" in state["shortcut_status"] or "aktiv" in state["shortcut_status"], state["shortcut_status"])
title = "BeamHold " + state["version"]
handle = focus(title)
check("Fenster gefunden", bool(handle), title)
user32.SetWindowPos(handle, 0, source.x() + 10, source.y() + 10, 0, 0, 0x0001 | 0x0004)
shot("0-aus")

DOWN, SPACE, CTRL, ALT, F = 0x28, 0x20, 0x11, 0x12, 0x46
keys(DOWN)
keys(SPACE)
wait(4)
state = send("status")
print(json.dumps(state, ensure_ascii=False))
check("Live mit Tastatur gestartet", state["mode"] == "live", state["error"])
if state["mode"] != "live":
    shot("1-fehler")
    send("quit")
    sys.exit(1)
target_name = state["output_screen"]["name"]
target_index = [s.name() for s in screens].index(target_name)
check("Ausgabe liegt auf dem zweiten Monitor", target_name != primary.name(), target_name)
check("Live zeigt den Laptop", near(projector("1-live"), "#c03030"), projector("1-live").name())

picture.color = QColor("#3050c0")
wait(2)
check("Live folgt Änderungen", near(projector("2-live-neu"), "#3050c0"), projector("2-live-neu").name())

keys(CTRL, ALT, F)
wait(1)
check("Strg+Alt+F hält das Bild", send("status")["mode"] == "frozen")
picture.color = QColor("#30a050")
wait(2)
check("Standbild bleibt stehen", near(projector("3-standbild"), "#3050c0"), projector("3-standbild").name())

send("black")
wait(1)
check("Schwarz", near(projector("4-schwarz"), "#000000"), projector("4-schwarz").name())
keys(CTRL, ALT, F)
wait(2)
check("Strg+Alt+F geht wieder live", near(projector("5-live"), "#30a050"), projector("5-live").name())

focus(title)
for _ in range(3):
    keys(DOWN)
check("Pfeiltasten schalten nicht um", send("status")["mode"] == "live")
keys(SPACE)
wait(1)
check("Aus", send("status")["mode"] == "stopped", send("status")["mode"])
check("Beamer ist wieder frei", not near(projector("6-aus"), "#30a050"))
keys(DOWN)
keys(SPACE)
wait(4)
check("Erneut live", send("status")["mode"] == "live", send("status")["error"])
check("Bild nach Neustart", near(projector("7-neustart"), "#30a050"))

with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", 0, winreg.KEY_SET_VALUE) as key:
    winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, 0)
result = ctypes.c_ulong()
user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 2, 1000, ctypes.byref(result))
wait(2)
laptop = shot("8-dunkel")[screens.index(primary)]
scale = primary.devicePixelRatio()
print("Fensterfarbe dunkel:", laptop.pixelColor(int(40 * scale), int(500 * scale)).name())
check("Dunkles Design folgt Windows", laptop.pixelColor(int(40 * scale), int(500 * scale)).lightness() < 80)

send("quit")
try:
    process.wait(10)
    check("App beendet sich", True)
except subprocess.TimeoutExpired:
    process.kill()
    check("App beendet sich", False)
sys.exit(1 if failed else 0)
