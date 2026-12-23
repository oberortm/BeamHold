#!/bin/sh
# Installiert BeamHold für den aktuellen Benutzer, ohne Root-Rechte.
# Aufruf im Quellordner: sh packaging/install-linux.sh [--uninstall]
set -eu

app_id=io.beamhold.BeamHold
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}
venv=$data/beamhold/venv
command=$HOME/.local/bin/beamhold
desktop=$data/applications/$app_id.desktop
icon=$data/icons/hicolor/scalable/apps/$app_id.svg

if [ "${1:-}" = "--uninstall" ]; then
    rm -rf "$venv"
    rmdir "$data/beamhold" 2>/dev/null || true
    rm -f "$command" "$desktop" "$icon"
    echo "BeamHold wurde entfernt."
    exit 0
fi

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    echo "Python 3.11 oder neuer wird benötigt." >&2
    exit 1
fi
if ! python3 -c 'import ensurepip, venv' 2>/dev/null; then
    echo "Das Python-Modul venv fehlt. Debian/Ubuntu: sudo apt install python3-venv" >&2
    exit 1
fi

mkdir -p "$data/beamhold" "$(dirname "$command")" "$(dirname "$desktop")" "$(dirname "$icon")"
python3 -m venv --clear "$venv"
"$venv/bin/python" -m pip install --quiet --disable-pip-version-check "$source_dir"
ln -sf "$venv/bin/beamhold" "$command"
install -m 644 "$source_dir/packaging/$app_id.svg" "$icon"
# Absolute path: desktops accept the entry (and the Wayland shortcut) even if
# ~/.local/bin is not in PATH.
sed "s|^Exec=.*|Exec=\"$venv/bin/beamhold\"|" "$source_dir/packaging/$app_id.desktop" > "$desktop"

if ! "$venv/bin/python" -c 'import PySide6.QtWidgets, PySide6.QtMultimediaWidgets' 2>/dev/null; then
    echo "Hinweis: Qt findet nicht alle Systembibliotheken. Siehe README, Abschnitt Linux." >&2
fi
if [ -x /sbin/ldconfig ] && ! /sbin/ldconfig -p | grep -q 'libxcb-cursor\.so\.0'; then
    echo "Hinweis: Für X11 fehlt libxcb-cursor. Debian/Ubuntu: sudo apt install libxcb-cursor0" >&2
fi
echo "BeamHold ist installiert. Start über das App-Menü oder mit: $command"
