import asyncio
import json
import shlex
from types import SimpleNamespace

import pytest

from beamhold import desktop_keys as keys


@pytest.fixture
def desktop(monkeypatch):
    """Answers commands from a table and records them."""
    calls, answers = [], {}

    def run(*command):
        calls.append(command)
        return next((answer for start, answer in answers.items() if " ".join(command).startswith(start)), "")
    monkeypatch.setattr(keys, "run", run)
    return calls, answers


@pytest.mark.parametrize("before,after", [("@as []", [keys.GNOME_PATH]), ("['/other/']", ["/other/", keys.GNOME_PATH])])
def test_gnome_key_keeps_other_shortcuts(desktop, before, after):
    calls, answers = desktop
    answers["gsettings get"] = before
    key = keys.GnomeKey({"Ctrl", "Alt"}, "F")
    assert ("gsettings", "set", f"{keys.MEDIA_KEYS}.custom-keybinding:{keys.GNOME_PATH}", "binding", '"<Control><Alt>f"') in calls
    assert calls[-1] == ("gsettings", "set", keys.MEDIA_KEYS, "custom-keybindings", str(after))
    answers["gsettings get"] = str(after)
    key.remove()
    assert calls[-2][-1] == str(after[:-1])


BIND = {"modmask": 12, "key": "F", "submap": "", "arg": ""}


@pytest.mark.parametrize("lua", [False, True])
def test_hyprland_key_in_both_config_languages(desktop, lua):
    calls, answers = desktop
    answers.update({"hyprctl binds": "[]", "hyprctl keyword": "use eval" if lua else "ok", "hyprctl eval": "ok"})
    key = keys.HyprlandKey({"Ctrl", "Alt"}, "F")
    expected = (("hyprctl", "eval", f'hl.bind("CTRL + ALT + F", hl.dsp.global("{keys.SHORTCUT}"))') if lua
                else ("hyprctl", "keyword", "bind", f"CTRL ALT, F, global, {keys.SHORTCUT}"))
    assert calls[-1] == expected
    key.remove()
    assert calls[-1] == (("hyprctl", "eval", 'hl.unbind("CTRL + ALT + F")') if lua
                         else ("hyprctl", "keyword", "unbind", "CTRL ALT, F"))


def test_hyprland_leaves_the_users_bindings_alone(desktop):
    calls, answers = desktop
    for own in ({"arg": keys.SHORTCUT}, {"dispatcher": "HL.Dispatcher(global)", "arg": "7"}):
        calls.clear()
        answers["hyprctl binds"] = json.dumps([{**BIND, **own}])
        keys.HyprlandKey({"Ctrl", "Alt"}, "F").remove()
        assert len(calls) == 1
    answers["hyprctl binds"] = json.dumps([BIND])
    with pytest.raises(RuntimeError, match="belegt"):
        keys.HyprlandKey({"Ctrl", "Alt"}, "F")


@pytest.mark.skipif(keys.sys.platform == "win32", reason="Linux desktops only")
def test_toggle_command_survives_spaces(monkeypatch, tmp_path):
    program = tmp_path / "Beam Hold" / "launch.py"
    program.parent.mkdir()
    program.write_text("")
    monkeypatch.setattr(keys.sys, "argv", [str(program)])
    assert shlex.split(keys.toggle_command()) == [keys.sys.executable, str(program), "--toggle"]
    program.chmod(0o755)
    assert shlex.split(keys.toggle_command()) == [str(program), "--toggle"]


class Bus:
    """KGlobalAccel that grants the keys it is told to."""
    def __init__(self, granted):
        self.granted, self.calls = granted, []

    def add_message_handler(self, handler):
        self.handler = handler

    async def call(self, message):
        from dbus_next import MessageType
        self.calls.append((message.member, message.body))
        body = [self.granted] if message.member == "setShortcutKeys" else []
        return SimpleNamespace(message_type=MessageType.METHOD_RETURN, body=body)


CTRL_ALT_F = 0x0C000046


@pytest.mark.skipif(keys.sys.platform == "win32", reason="Linux desktops only")
def test_kde_key_fires_only_for_its_own_action():
    bus, fired = Bus([[[CTRL_ALT_F, 0, 0, 0]]]), []
    key = keys.KdeKey(bus, lambda: fired.append(True))
    asyncio.run(key.add({"Ctrl", "Alt"}, "F"))
    assert bus.calls[-1][1][1] == [[[CTRL_ALT_F, 0, 0, 0]]]
    for action in ("other", "toggle"):
        bus.handler(SimpleNamespace(interface="org.kde.kglobalaccel.Component", member="globalShortcutPressed",
                                    body=["beamhold", action, 0]))
    assert fired == [True]


@pytest.mark.skipif(keys.sys.platform == "win32", reason="Linux desktops only")
@pytest.mark.parametrize("granted", [[], [[[0, 0, 0, 0]]]])
def test_kde_key_reports_a_taken_combination(granted):
    bus = Bus(granted)
    with pytest.raises(RuntimeError, match="belegt"):
        asyncio.run(keys.KdeKey(bus, None).add({"Ctrl", "Alt"}, "F"))
    assert bus.calls[-1][0] == "unRegister"
