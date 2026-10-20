"""Fast command entry point. Does not load the UI or multimedia libraries."""
import getpass
import hashlib
import json
import os
import sys
from PySide6.QtCore import QCoreApplication
from PySide6.QtNetwork import QLocalSocket

IDENTITY = hashlib.sha256((getpass.getuser() + str(getattr(os, "getuid", lambda: "")())).encode()).hexdigest()[:16]
SERVER_NAME = "beamhold-" + IDENTITY
if os.environ.get("BEAMHOLD_INSTANCE"):
    SERVER_NAME += "-" + hashlib.sha256(os.environ["BEAMHOLD_INSTANCE"].encode()).hexdigest()[:8]
COMMANDS = ("toggle", "freeze", "live", "black", "status", "show", "quit")


def send_command(command):
    socket = QLocalSocket()
    socket.connectToServer(SERVER_NAME)
    if not socket.waitForConnected(800):
        return None
    socket.write((command + "\n").encode())
    socket.flush()
    if not socket.canReadLine() and not socket.waitForReadyRead(2000):
        return {"ok": False, "error": "Die App antwortet nicht."}
    try:
        return json.loads(bytes(socket.readAll()))
    except (ValueError, UnicodeError):
        return {"ok": False, "error": "Ungültige Antwort."}


def main(command):
    app = QCoreApplication(sys.argv[:1])
    result = send_command(command)
    if result is None:
        result = {"ok": False, "error": "BeamHold läuft nicht. Zuerst die App starten."}
    if sys.stdout:
        print(json.dumps(result, ensure_ascii=False))
    return 0 if result['ok'] else 1
