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

23. Dezember 2026 · Ubuntu 24.04 (Container) und NixOS unstable (VM), beide ohne GPU · Python 3.13 · PySide6 6.12.1 · Stand nach 0.1.5 mit neuer Oberfläche und eigener Wayland-Aufnahme

Alle Prüfungen liefen mit zwei virtuellen Monitoren (1280×720 und 1920×1080). Ein echter Laptop mit Beamer unter Linux wurde noch nicht getestet. Die Messwerte zum Bildfluss stammen von reiner CPU-Darstellung; mit GPU und echtem Beamer können sie abweichen.

- Automatische Tests: 65 bestanden, 3 Windows-Tests übersprungen.
- X11: je 12 Starts ohne Fenstermanager sowie mit Openbox, i3, Xfwm4 und Metacity, 60 von 60 mit Bild auf dem richtigen Monitor. Mit eigener Wayland-Aufnahme erneut 30 von 30. Vor der Korrektur scheiterten 9 von 12 (Openbox) beziehungsweise alle Starts (i3, Xfwm4).
- X11: Strg+Alt+F über simulierte Tastendrücke, Standbild bei weiterlaufendem Laptop-Bildschirm, Fortsetzen und eingezeichneter Mauszeiger per Bildschirmfoto geprüft.
- KDE Plasma 6.8 (VM, ohne Plasma-Leiste): Live auf dem richtigen Monitor mit Mauszeiger, Standbild und Fortsetzen mit Strg+Alt+F über die virtuelle Tastatur, ohne Bestätigung des Kürzels. Beim Beenden verschwindet der Eintrag. KWin lief ohne GPU nur mit `KWIN_DRM_USE_MODIFIERS=0` und `KWIN_DRM_NO_AMS=1` stabil.
- KDE Plasma 5.27 (VM): wie Plasma 6. Vorher kam kein Bild an: KWin 5 kennzeichnet seinen gemeinsamen Speicher nicht als einblendbar, deshalb blieb er für PipeWire und Qt unlesbar. BeamHold blendet ihn jetzt selbst ein.
- GNOME 46: Live, Standbild und Fortsetzen mit automatisch angelegtem Strg+Alt+F, Mauszeiger im Bild, Eintrag nach dem Beenden entfernt. Im Stand davor blieb das Beamerbild nach den ersten Bildern stehen, weil Qt das Ausgabefenster nach einer Verzögerung von 100 ms als verdeckt behandelte; der frühere Eintrag „Live“ zu GNOME war insofern falsch.
- Hyprland (VM): Live mit Mauszeiger, Standbild und Fortsetzen mit automatisch gesetztem Strg+Alt+F, Bindung nach dem Beenden entfernt. Das Auswahlfenster von Hyprland öffnete sich in der VM nicht und wurde durch eine feste Auswahl ersetzt. Geprüft mit Lua-Konfiguration; die ältere Syntax nur in automatischen Tests.
- Sway mit xdg-desktop-portal-wlr: Live auf dem richtigen Monitor. Ohne Mausgerät in der Testumgebung ließ sich der Zeiger dort nicht prüfen.
- Bildfluss unter Sway, Quelle 1920×1080 mit ständig wechselndem Inhalt, Aufnahme auf 60 Hz begrenzt: 58,7 Bilder/s mit der eigenen Aufnahme, 24,4 mit der von Qt. Verzögerung vom Laptopbild zum Ausgabebild (30 Proben, Median): 44 ms statt 80 ms. Die Kopie eines Bildes dauert 1,7 ms.
- In den VMs ohne Hardwarebeschleunigung hinkt das Ausgabebild mehrere Sekunden nach, abhängig von der Auflösung.
- Installationsskript: Installation, Start und Deinstallation in einem leeren Benutzerordner.
- NixOS: Paket mit `nixos-unstable` gebaut, unter X11 und in der NixOS-VM gestartet.
- Arch: Paket mit `makepkg` unter Ubuntu gebaut, ohne Prüfung der Arch-Abhängigkeiten. Auf Arch nicht getestet.
- Windows: Der Workflow `windows.yml` testet diesen Stand auf einer Windows-VM von GitHub mit zweitem virtuellem Monitor und bedient dabei die fertige EXE.
