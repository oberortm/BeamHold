"""Start a built BeamHold in demo mode and drive it through its real commands.

Usage: python tests/smoke_package.py dist/BeamHold/BeamHold[.exe]
"""
import json
import os
import subprocess
import sys
import time

from PySide6.QtCore import QCoreApplication

os.environ["BEAMHOLD_INSTANCE"] = "smoke-test"  # before the server name is computed
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from beamhold.control import send_command  # noqa: E402


def expect(command, mode):
    status = send_command(command)
    print(command, json.dumps(status, ensure_ascii=False), flush=True)
    assert status and status["ok"] and status["mode"] == mode, f"{command}: {mode} erwartet"
    return status


app = QCoreApplication([])
process = subprocess.Popen([sys.argv[1], "--demo"])
try:
    deadline = time.monotonic() + 60
    while (send_command("status") or {}).get("mode") != "live":
        assert process.poll() is None, f"App beendet mit {process.returncode}"
        assert time.monotonic() < deadline, "Demo wurde nicht live"
        time.sleep(0.5)
    before = expect("status", "live")["frames_received"]
    time.sleep(1)
    assert expect("status", "live")["frames_received"] > before
    for command, mode in (("freeze", "frozen"), ("live", "live"), ("black", "black"), ("live", "live")):
        expect(command, mode)
    send_command("quit")
    assert process.wait(timeout=20) == 0
finally:
    if process.poll() is None:
        process.kill()
