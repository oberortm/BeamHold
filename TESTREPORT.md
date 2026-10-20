# BeamHold 0.1.2 – Teststand

Datum: 20. Oktober 2026. Windows, Python 3.12.14, PySide6 6.12.0.

## Automatische Tests

`python -m pytest -q` im Quellordner, `QT_QPA_PLATFORM=offscreen`: **26 bestanden**.

Geprüft wurden unter anderem:

- Freeze behält die tatsächlichen Pixel des ausgegebenen Bildes, während neue Bilder eintreffen.
- Fortsetzen zeigt das neueste Bild.
- Aufnahmefehler lassen keine später eintreffenden Bilder mehr zur Ausgabe durch.
- Die echte Ausgabe bleibt bis zum ersten aufgenommenen Bild unsichtbar.
- Stoppen entfernt das Ausgabefenster.
- Quelle und Ausgabe auf demselben Bildschirm werden zurückgewiesen.
- Ein als Beamer ausgewählter Bedienbildschirm wird zurückgewiesen.
- Bei fehlerhafter Fensterplatzierung wird das Ausgabefenster entfernt.
- Wird aus einem Bildschirm eine Anordnung mit zwei Bildschirmen, wird der neue Monitor als Ausgabe vorgeschlagen.
- Frame-Mailbox und Shortcut-Parsing.

## Windows-Paket

Die neu gebaute EXE 0.1.2 wurde mit synthetischen Demobildern und unsichtbarer Qt-Ausgabe (`offscreen`) gestartet. Die lokale Steuerung meldete für Live, Freeze, Fortsetzen, Schwarz und erneutes Fortsetzen jeweils den erwarteten Zustand. Beenden lieferte Exit-Code 0. Dieser Pakettest lief außerhalb der eingeschränkten Ausführungsumgebung; innerhalb davon konnte der Test keine Verbindung zur lokalen Steuerung herstellen.

## Ausstehende Hardwareprüfung

Beim aktuellen Test war der externe Monitor laut Nutzer nicht angeschlossen. Windows meldete eine Anzeigefläche. Deshalb wurde der gemeldete schwarze Laptopbildschirm mit zwei physischen Displays noch nicht reproduziert und die neue Platzierung noch nicht am Monitor bestätigt.

Die Tests mit synthetischen Bildern prüfen den Bildfluss, nicht die tatsächliche HDMI-Ausgabe oder die Latenz. Eine bestimmte Bildrate oder Verzögerung wird nicht zugesichert.

Arch, NixOS, Wayland, X11 und physische Tastendrücke wurden in diesem Durchlauf nicht getestet. Die Linux-Paketdateien sind enthalten; die Zusammenarbeit mit dem jeweiligen Compositor benötigt einen Test auf dem Zielgerät.

## Nächster Monitor-Test

1. Monitor anschließen, in Windows `Win+P → Erweitern`.
2. Version 0.1.2 auf dem Laptop öffnen. Laptop als Quelle, externen Monitor als Ausgabe wählen.
3. Starten: Der Laptop bleibt bedienbar, der Monitor zeigt denselben Inhalt.
4. `Strg+Alt+F`: Monitor bleibt beim letzten Bild; am Laptop ein anderes Fenster öffnen.
5. Zur Präsentation zurückwechseln und `Strg+Alt+F` erneut drücken: Monitor zeigt wieder den aktuellen Inhalt.
6. Stoppen: Das Ausgabefenster wird geschlossen.
