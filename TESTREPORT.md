# BeamHold 0.1.5 – Teststand

20. Oktober 2026 · Windows · Python 3.12.14 · PySide6 6.12.0

## Aktuelle Änderung

Die Maus wird direkt in die Videopixel eingezeichnet. Das zusätzliche Cursor-Fenster aus 0.1.4 wurde vollständig entfernt. Die Platzierung des Beamerfensters entspricht weiterhin 0.1.3. Bei einer schon laufenden anderen Version warnt der Start jetzt vor der Verwechslung.

## Automatische Tests

33 Tests bestanden mit `python -m pytest -q` und `QT_QPA_PLATFORM=offscreen`.

- Tatsächliche Pixel einschließlich Mauszeiger bleiben während Freeze unverändert, während die Aufnahme neue Bilder liefert.
- Fortsetzen zeigt das neueste Bild und die aktuelle Cursorposition/-form.
- Mausbewegungen aktualisieren auch ein statisches Bild; vorherige Zeigerpositionen hinterlassen keine Spuren.
- Die ursprünglichen Aufnahmebilder werden nicht verändert.
- DPI-Skalierung, Hotspot, Letterboxing und negative Monitorpositionen.
- Windows-Pfeil-, Text- und Hand-Cursor mit sichtbaren und transparenten Pixeln.
- Start ohne vorzeitiges schwarzes Fenster; getrennte Quelle/Ausgabe; fehlerhafte Platzierung und Stoppen schließen die Ausgabe.
- Hotplug-Auswahl, Frame-Mailbox, Shortcut-Parsing und Fehlerzustände.

Die gebaute EXE 0.1.5 bestand zusätzlich den isolierten Demo-Test über die lokale Steuerung: Live, Freeze, Fortsetzen, Schwarz und erneut Live; Beenden mit Exit-Code 0. Dieser Pakettest verwendet synthetische Demobilder, keine echte Cursor-Einzeichnung.

## Lokale Zeitmessung

Vier Sekunden Laptop-Aufnahme ohne Ausgabe und ohne Speicherung. 82 Bilder verarbeitet, keine Aufnahmefehler. Gemessen wurden Umwandlung des aufgenommenen Bildes, Cursor-Erfassung und Einzeichnung:

- Median: 16,39 ms
- 95. Perzentil: 20,30 ms
- Maximum einschließlich Startphase: 66,67 ms

Diese Werte sind keine Ende-zu-Ende-Latenz und keine Zusage für andere Geräte.

## Beamerprüfung

Der Nutzer bestätigte erneut, dass Version 0.1.3 mit EPSON-Beamer spiegelt und einfriert, aber den Mauszeiger nicht zeigt. Ein später ausgelesener fehlerhafter Prozess war der alte Build aus `work/debug-dist`; er wurde beendet.

Ein Test der Cursor-Fenster-Version 0.1.4 meldete zwar sichtbare Ausgabe, der Nutzer meldete jedoch weiterhin einen schwarzen Laptop. Deshalb gilt die sichtbare Funktion dieser Variante nicht als bestätigt.

Beim anschließenden Test der direkten Einzeichnung aus 0.1.5 erkannte Windows nur noch den Laptop. Die sichtbare Ausgabe dieser neuen Variante am Beamer ist daher noch zu bestätigen.

## Nächster Hardwaretest

Alle alten BeamHold-Fenster schließen, 0.1.5 öffnen und die Versionsnummer in der Titelleiste prüfen. Beamer anschließen, Windows auf Erweitern stellen. Quelle Laptop, Ausgabe EPSON wählen. Starten, Maus bewegen, mit Strg+Alt+F einfrieren, am Laptop weiterarbeiten und danach wieder fortsetzen.

## Linux

23. Dezember 2026 · Ubuntu 24.04 (Container, ohne GPU) · Python 3.13 · PySide6 6.12.1 · Stand nach 0.1.5

Alle Prüfungen liefen mit zwei virtuellen Monitoren (1280×720 und 1920×1080). Ein echter Laptop mit Beamer unter Linux wurde noch nicht getestet.

- Automatische Tests: 34 bestanden, 3 Windows-Tests übersprungen.
- X11: je 12 Starts ohne Fenstermanager sowie mit Openbox, i3, Xfwm4 und Metacity. Ausgabe jedes Mal auf dem richtigen Monitor. Vorher scheiterten 9 von 12 (Openbox) beziehungsweise alle Starts (i3, Xfwm4).
- X11: Strg+Alt+F über simulierte Tastendrücke, Standbild bei weiterlaufendem Laptop-Bildschirm, Fortsetzen und eingezeichneter Mauszeiger per Bildschirmfoto geprüft.
- Wayland: Sway mit PipeWire und xdg-desktop-portal-wlr, 6 von 6 Starts mit Bild auf dem richtigen Monitor, auch bei einer auf 30 Hz begrenzten Aufnahme. Der Mauszeiger ist nicht im Bild.
- Wayland-Shortcut: xdg-desktop-portal aus Ubuntu 24.04 und Version 1.22.1 mit simuliertem Desktop-Backend. KDE, GNOME und Hyprland wurden nicht getestet.
- Installationsskript: Installation, Start und Deinstallation in einem leeren Benutzerordner.
- NixOS: Paket mit `nixos-unstable` gebaut und unter X11 gestartet. Das ist kein Test auf einem vollständigen NixOS-System.
- Arch: Paket mit `makepkg` unter Ubuntu gebaut, ohne Prüfung der Arch-Abhängigkeiten. Auf Arch nicht getestet.
