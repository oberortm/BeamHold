# Zu BeamHold beitragen

Fehlerberichte, Verbesserungen und Pull Requests sind willkommen.

## Lokal entwickeln

Python 3.11 oder neuer verwenden, eine virtuelle Umgebung anlegen und im
Projektordner ausführen:

```sh
python -m pip install -e '.[test]'
python -m pytest -q
python -m beamhold --demo
```

Die Demo verwendet ein synthetisches Testbild. Für die echte Bildschirmaufnahme
sind zwei getrennte Anzeigen im erweiterten Desktop erforderlich.

## Fehler melden

Bitte die BeamHold-Version aus der Titelleiste sowie Betriebssystem,
Desktop-Umgebung und gegebenenfalls Wayland/X11 nennen. Bei Problemen mit der
Ausgabe helfen Auflösung, Skalierung und Anordnung beider Displays, die gewählte
Quelle/Ausgabe und möglichst kurze Schritte zum Nachstellen.

Ein Status ohne Bilddaten lässt sich mit `beamhold --status` auslesen. Unter
Windows kann dafür der Quellstart im Terminal verwendet werden:

```powershell
.\.venv\Scripts\python.exe packaging/launch.py --status
```

## Änderungen prüfen

Beschreibe im Pull Request das Problem, die Änderung und die tatsächlich
ausgeführten Tests. Bei Änderungen am Bildfluss sind besonders wichtig:

- Live-Ausgabe, Freeze und Fortsetzen auf dem richtigen Monitor.
- Keine Änderung des Standbilds durch spätere Aufnahmebilder oder Mausbewegungen.
- Stoppen, Aufnahmefehler und Trennen des Beamers.
- Unterschiedliche DPI-Skalierungen und Monitorpositionen.

Automatische Tests ersetzen keine Prüfung am echten Beamer. Nicht geprüfte
Plattformen bitte ausdrücklich als ungetestet kennzeichnen.

## Lizenz und Nennung

Das Projekt steht unter der [MIT-Lizenz](LICENSE). Beiträge sollen unter dieser
Lizenz bereitgestellt werden. Der bestehende Copyright- und Lizenzhinweis muss
bei Weitergabe erhalten bleiben.
