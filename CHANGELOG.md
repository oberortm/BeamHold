# Versionshistorie

Die Entwicklung begann im Oktober 2026. Die Git-Historie wurde danach aus den
erhaltenen Artefakten aufgebaut. Die Commit-Daten zeigen den Importzeitpunkt.
Sie stellen keine vorgetäuschte laufende Git-Aufzeichnung der Entwicklung dar.

| Version | Änderung | Erhaltener Stand |
| --- | --- | --- |
| 0.1.0 | Erste Spiegelung mit Freeze-Shortcut | Dokumentations-Commit mit Prüfsumme des lokalen Windows-Artefakts; kein vollständiger Quellstand |
| 0.1.1 | Minimalistische Oberfläche und Windows-Paket | Dokumentations-Commit mit Prüfsumme des lokalen Windows-Artefakts; kein vollständiger Quellstand |
| 0.1.2 | Getrennte Bildschirme prüfen, Ausgabe erst beim ersten Bild zeigen, Stoppen schließt Ausgabe | Vollständiger Quellimport, Tag `v0.1.2`; Fensterplatzierung noch fehlerhaft |
| 0.1.3 | Native Fensterposition ausdrücklich auf den Beamer setzen | Vollständiger Quellimport, Tag `v0.1.3`; Spiegelung und Freeze am EPSON-Beamer bestätigt |
| 0.1.4 | Windows-Mauszeiger über separates Cursor-Fenster | Vollständiger Quellimport, Tag `v0.1.4`; vom Nutzer als problematisch gemeldet, nicht zum Einsatz empfohlen |
| 0.1.5 | Mauszeiger direkt in Videopixel zeichnen, Cursor-Fenster entfernen, andere laufende Versionen erkennen | Vollständiger Quellimport, Tag `v0.1.5`; lokale Tests bestanden, abschließender Beamer-Test ausstehend |
| Unveröffentlicht | Linux: Platzierung und Mauszeiger auf X11, Aufnahme und Shortcut auf Wayland, Installationsskript, reparierte Arch-/Nix-Paketdateien | Commit auf Basis von 0.1.5; mit virtuellen Monitoren geprüft, Beamer-Test ausstehend |
| Unveröffentlicht | Neue Oberfläche: Bild am Beamer mit Live, Standbild, Schwarz und Aus, eigene Einstellungen, dunkles Design | Unter Windows und Linux mit virtuellen Monitoren geprüft, Beamer-Test ausstehend |
| Unveröffentlicht | Wayland: eigene PipeWire-Aufnahme mit Mauszeiger, Bild auch unter KDE Plasma 5, Beamerbild bleibt unter GNOME nicht mehr stehen, Strg+Alt+F ohne Einrichtung in KDE, GNOME und Hyprland | In virtuellen Umgebungen geprüft, Beamer-Test ausstehend |

Quellarchive, Prüfsummen und Einschränkungen sind unter [history/](history/README.md)
dokumentiert. Die Tags markieren die importierten Entwicklungsstände; Änderungen
an der öffentlichen Dokumentation folgen als separate Commits auf `main`.
