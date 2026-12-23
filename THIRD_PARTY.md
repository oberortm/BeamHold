# Abhängigkeiten

BeamHold-Quellcode: MIT, siehe LICENSE.

Die Windows-Ausgabe enthält dynamisch geladene Bibliotheken. Der Ordner `_internal` gehört zur Anwendung; Bibliotheken sind nicht statisch in den BeamHold-Code eingebaut.

- Python 3.12: Python Software Foundation License; https://www.python.org/downloads/source/
- PySide6 / Shiboken6 / Qt 6.12.0: Qt for Python und verwendete Qt-Module unter ihren jeweiligen LGPL/GPL-/kommerziellen Lizenzoptionen. Informationen und Quellcode: https://www.qt.io/qt-for-python und https://download.qt.io/official_releases/qt/ sowie https://code.qt.io/pyside/pyside-setup.git/
- FFmpeg-Bibliotheken aus dem Qt-Paket: Lizenzbedingungen und Quellcode abhängig von der mit Qt ausgelieferten Build-Konfiguration; https://www.qt.io/licensing/ und https://ffmpeg.org/download.html
- PyInstaller 6.22.3: GPL mit Bootloader-Ausnahme; https://pyinstaller.org/en/stable/license.html
- python-xlib 0.33 (Linux): LGPL; https://github.com/python-xlib/python-xlib
- dbus-next 0.2.3 (Linux): MIT; https://github.com/altdesktop/python-dbus-next
- Schrift Geist (Regular, Medium): SIL Open Font License 1.1, Lizenztext in `beamhold/fonts/OFL.txt`; https://github.com/vercel/geist-font

Mitgelieferte Lizenztexte aus den Python-Paketen befinden sich im Windows-Paket im Ordner `licenses`. Die LGPL-Rechte zum Untersuchen, Austauschen und Debuggen der betreffenden Bibliotheken bleiben bestehen. Vor öffentlicher Weiterverteilung einer veränderten Binärfassung deren konkrete Lizenz- und Quellcodebereitstellungspflichten prüfen.
