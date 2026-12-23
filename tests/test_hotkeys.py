import pytest
from beamhold.hotkeys import parse_shortcut, portal_trigger


@pytest.mark.parametrize("shortcut,expected", [
    ("Ctrl+Alt+F", "CTRL+ALT+f"),
    ("Ctrl+Shift+P", "CTRL+SHIFT+p"),
    ("F8", "F8"),
    ("Meta+F12", "LOGO+F12"),
    ("Alt+1", "ALT+1"),
])
def test_portal_key_mapping(shortcut, expected):
    assert portal_trigger(shortcut) == expected


@pytest.mark.parametrize("shortcut", ["", "F", "Shift+A", "Ctrl+", "Ctrl+F99", "Ctrl+Ö", "Ctrl+A, Ctrl+B", "Control+A"])
def test_reject_unsupported_or_text_intercepting_shortcuts(shortcut):
    with pytest.raises(ValueError):
        parse_shortcut(shortcut)


def test_app_id_matches_the_installed_desktop_file():
    from pathlib import Path
    from beamhold.hotkeys import APP_ID
    packaging = Path(__file__).resolve().parents[1] / "packaging"
    assert (packaging / f"{APP_ID}.desktop").is_file()
