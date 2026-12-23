"""Key bindings for Wayland desktops whose shortcut portal does not assign a key by itself.

The bindings exist only while BeamHold runs and never replace one of the user's own.
"""
import ast
import asyncio
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from .portal import APP_ID

SHORTCUT = APP_ID + ":toggle"
MEDIA_KEYS = "org.gnome.settings-daemon.plugins.media-keys"
GNOME_PATH = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/beamhold/"


def run(*command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=5)
    output = result.stdout.strip()
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or output or f"{command[0]} ist fehlgeschlagen")
    return output


def on_gnome():
    return "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")


def on_hyprland():
    return "HYPRLAND_INSTANCE_SIGNATURE" in os.environ


def on_kde():
    return "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")


def toggle_command():
    """Command line that toggles this installation, however it was started."""
    program = Path(sys.argv[0]).resolve()
    if program.name == "__main__.py":
        code = f"import sys; sys.path.insert(0, {str(program.parents[1])!r}); from beamhold.launcher import main; main()"
        return shlex.join([sys.executable, "-c", code, "--toggle"])
    start = [str(program)] if os.access(program, os.X_OK) else [sys.executable, str(program)]
    return shlex.join(start + ["--toggle"])


class GnomeKey:
    """A custom shortcut in the GNOME keyboard settings."""
    def __init__(self, mods, key):
        names = (("Ctrl", "<Control>"), ("Alt", "<Alt>"), ("Shift", "<Shift>"), ("Meta", "<Super>"))
        binding = "".join(name for mod, name in names if mod in mods) + (key.lower() if len(key) == 1 else key)
        for name, value in (("name", "BeamHold: Standbild / Live"), ("command", toggle_command()), ("binding", binding)):
            # JSON strings are valid GVariant text.
            run("gsettings", "set", f"{MEDIA_KEYS}.custom-keybinding:{GNOME_PATH}", name, json.dumps(value, ensure_ascii=False))
        paths = self.paths()
        if GNOME_PATH not in paths:
            self.write(paths + [GNOME_PATH])

    @staticmethod
    def paths():
        return ast.literal_eval(run("gsettings", "get", MEDIA_KEYS, "custom-keybindings").removeprefix("@as "))

    @staticmethod
    def write(paths):
        run("gsettings", "set", MEDIA_KEYS, "custom-keybindings", str(paths))

    def remove(self):
        self.write([path for path in self.paths() if path != GNOME_PATH])
        run("gsettings", "reset-recursively", f"{MEDIA_KEYS}.custom-keybinding:{GNOME_PATH}")


class HyprlandKey:
    """A runtime binding to the shortcut that the portal has registered."""
    def __init__(self, mods, key):
        self.added = False
        masks = (("Shift", 1, "SHIFT"), ("Ctrl", 4, "CTRL"), ("Alt", 8, "ALT"), ("Meta", 64, "SUPER"))
        mask = sum(value for mod, value, _ in masks if mod in mods)
        names = [name for mod, _, name in masks if mod in mods]
        binds = json.loads(run("hyprctl", "binds", "-j"))
        taken = [bind for bind in binds if bind["modmask"] == mask and bind["key"].upper() == key and not bind.get("submap")]
        # A Lua configuration hides which global shortcut a binding belongs to.
        if (any(SHORTCUT in str(bind.get("arg", "")) for bind in binds)
                or any(bind.get("dispatcher") == "HL.Dispatcher(global)" for bind in taken)):
            return  # bound in the user's own configuration
        if taken:
            raise RuntimeError("Tastenkombination ist in Hyprland schon belegt")
        self.classic = f"{' '.join(names)}, {key}"
        self.lua = json.dumps(" + ".join(names + [key]))
        self.apply(f"bind = {self.classic}, global, {SHORTCUT}", f'hl.bind({self.lua}, hl.dsp.global("{SHORTCUT}"))')
        self.added = True

    @staticmethod
    def apply(classic, lua):
        """Hyprland takes either its classic or its Lua syntax, depending on the user's configuration."""
        keyword, value = classic.split(" = ", 1)
        first = run("hyprctl", "keyword", keyword, value)
        if first != "ok":
            second = run("hyprctl", "eval", lua)
            if second != "ok":
                raise RuntimeError(second or first)

    def remove(self):
        if self.added:
            self.apply(f"unbind = {self.classic}", f"hl.unbind({self.lua})")


class KdeKey:
    """A shortcut registered with KGlobalAccel, like KDE's own programs do it."""
    SERVICE = "org.kde.kglobalaccel"
    ACTION = ["beamhold", "toggle", "BeamHold", "Standbild / Live"]
    PRESENT, REPLACE_SAVED = 2, 4

    def __init__(self, bus, fire):
        self.bus, self.fire = bus, fire

    async def call(self, member, signature, body, service=SERVICE, path="/kglobalaccel", interface="org.kde.KGlobalAccel"):
        from dbus_next import Message, MessageType
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination=service, path=path, interface=interface, member=member, signature=signature, body=body)), 15)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.body[0] if reply.body else reply.error_name)
        return reply.body

    def handle(self, message):
        if (message.interface == "org.kde.kglobalaccel.Component" and message.member == "globalShortcutPressed"
                and message.body[:2] == self.ACTION[:2]):
            self.fire()

    async def add(self, mods, key):
        values = {"Shift": 0x02000000, "Ctrl": 0x04000000, "Alt": 0x08000000, "Meta": 0x10000000}  # Qt.KeyboardModifier
        code = ord(key) if len(key) == 1 else 0x01000030 + int(key[1:]) - 1  # Qt.Key
        code += sum(values[mod] for mod in mods)
        self.bus.add_message_handler(self.handle)
        await self.call("AddMatch", "s", [f"type='signal',sender='{self.SERVICE}',member='globalShortcutPressed'"],
                        "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus")
        await self.call("doRegister", "as", [self.ACTION])
        assigned = (await self.call("setShortcutKeys", "asa(ai)u", [
            self.ACTION, [[[code, 0, 0, 0]]], self.PRESENT | self.REPLACE_SAVED]))[0]
        if not any(keys[0][0] == code for keys in assigned):
            await self.remove()
            raise RuntimeError("Tastenkombination ist in KDE schon belegt")

    async def remove(self):
        await self.call("unRegister", "as", [self.ACTION])
