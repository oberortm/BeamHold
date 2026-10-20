# BeamHold 0.1.4 – Teststand

Datum: 20. Oktober 2026. Windows, Python 3.12.14, PySide6 6.12.0.

## Automatische Tests

`python -m pytest -q` im Quellordner, `QT_QPA_PLATFORM=offscreen`: **32 bestanden**.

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
- Cursor-Mapping bei unterschiedlicher DPI-Skalierung, Letterboxing und negativen Monitorpositionen.
- Cursorposition und -bild bleiben während Freeze erhalten; Fortsetzen übernimmt die aktuelle Position und Form.
- Die Cursor-Anzeige verschwindet bei Schwarz und Stoppen.
- Echte Windows-Pfeil-, Text- und Hand-Cursor liefern sichtbare Pixel und transparente Bereiche.

## Mauszeiger in 0.1.4

Die Windows-Erfassung des aktuellen Mauszeigers wurde nativ geprüft: gültiges Cursorbild mit 32 × 32 Pixeln. Die Form wird über GetCursorInfo/GetIconInfo und DrawIconEx gelesen; von GetIconInfo erzeugte Bitmap-Ressourcen werden wieder freigegeben.

Der abschließende Beamer-Test war nicht möglich, weil Windows zu diesem Zeitpunkt nur noch den Laptop erkannte. Die sichtbare Cursor-Ausgabe am Beamer muss deshalb beim nächsten Anschluss bestätigt werden. Die automatische Freeze-Prüfung verwendet synthetische Cursorpositionen und kontrolliert sowohl Position als auch Bild.

## Windows-Paket

Die EXE 0.1.4 wurde mit synthetischen Demobildern und unsichtbarer Qt-Ausgabe (`offscreen`) gestartet. Die lokale Steuerung meldete für Live, Freeze, Fortsetzen, Schwarz und erneutes Fortsetzen jeweils den erwarteten Zustand. Beenden lieferte Exit-Code 0. Dieser Pakettest lief außerhalb der eingeschränkten Ausführungsumgebung; innerhalb davon konnte der Test zuvor keine Verbindung zur lokalen Steuerung herstellen. In der synthetischen Demo ist die neue Cursor-Anzeige absichtlich nicht aktiv.

## Hardwareprüfung und Korrektur in 0.1.3

Der Nutzer hat einen EPSON-Beamer angeschlossen. Laptop: Qt-Geometrie [0, 0, 1536, 864]; Beamer: [1920, 0, 1920, 1080].

Der Fehler in 0.1.2 wurde reproduziert: Das versteckte QWidget meldete bereits die gewünschte Beamergeometrie, sein natives QWindow stand aber noch bei [511, 215, 512, 384] auf dem Laptop. Die Platzierungsprüfung stoppte deshalb die Ausgabe nach dem ersten aufgenommenen Bild.

Die Korrektur setzt vor dem Anzeigen zusätzlich Bildschirm und Geometrie direkt am nativen QWindow. Beim erneuten viersekündigen Test des korrigierten Quellcodes: Zustand Live, 98 empfangene Bilder, sichtbare Ausgabe auf EPSON PJ, kein Fehler. Der Nutzer bestätigte ausdrücklich, dass sein Laptopbild während dieses Tests am Beamer zu sehen war. Beide Diagnoseprozesse wurden automatisch beendet.

Der Nutzer bestätigte anschließend, dass Spiegelung und Freeze in 0.1.3 am Beamer funktionieren; lediglich der Zeiger fehlte. Eine bestimmte Bildrate oder Ende-zu-Ende-Verzögerung wird nicht zugesichert.

Arch, NixOS, Wayland und X11 wurden in diesem Durchlauf nicht getestet. Die Linux-Paketdateien sind enthalten; die Zusammenarbeit mit dem jeweiligen Compositor benötigt einen Test auf dem Zielgerät. Die zusätzliche Cursor-Erfassung in 0.1.4 ist Windows-spezifisch.

## Nächster Monitor-Test

1. Monitor anschließen, in Windows `Win+P → Erweitern`.
2. Version 0.1.4 auf dem Laptop öffnen. Laptop als Quelle, externen Monitor als Ausgabe wählen.
3. Starten: Der Laptop bleibt bedienbar, der Monitor zeigt denselben Inhalt.
4. Maus bewegen und Formwechsel über Text prüfen. `Strg+Alt+F`: Monitor einschließlich Mauszeiger bleibt beim letzten Bild; am Laptop ein anderes Fenster öffnen und die Maus bewegen.
5. Zur Präsentation zurückwechseln und `Strg+Alt+F` erneut drücken: Monitor zeigt wieder den aktuellen Inhalt.
6. Stoppen: Das Ausgabefenster wird geschlossen.
