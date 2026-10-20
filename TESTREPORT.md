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

Arch-/NixOS-Paketdateien liegen bei. Linux/Wayland/X11 wurden hier nicht getestet. Die zusätzliche Cursor-Einzeichnung betrifft Windows; Linux verwendet weiterhin die Cursor-Darstellung seines Aufnahme-Backends.
