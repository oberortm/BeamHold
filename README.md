# BeamHold

Von **[oberortm](https://github.com/oberortm)** · [MIT-Lizenz](LICENSE)

Eigene, lokale Desktop-App zum Spiegeln und Einfrieren eines Laptop-Bildschirms auf einem Beamer. Kein OBS erforderlich. Version **0.1.5**, minimalistische Oberfläche.

![BeamHold in den Zuständen Live und Standbild, hell und dunkel](docs/beamhold.png)

Oben steht, was der Beamer zeigt, darunter wählst du **Live**, **Standbild**, **Schwarz** oder **Aus**. Beim Standbild siehst du genau das Bild, das am Beamer stehen bleibt. Bildschirme, Taste und Demo liegen in den Einstellungen oben rechts. Hell oder dunkel richtet sich nach dem System.

Das sichtbare Ergebnis ist wie beim Duplizieren. Technisch müssen die Anzeigen im System auf **Erweitern** stehen, damit BeamHold das Beamerbild unabhängig vom Laptop anhalten kann.

## Projektstatus

Version 0.1.3 wurde vom Autor unter Windows mit einem EPSON-Beamer für Spiegelung und Freeze bestätigt. Die aktuelle Version 0.1.5 zeichnet zusätzlich den Mauszeiger direkt in die Videobilder ein; ihr abschließender Beamer-Test steht noch aus. 33 lokale Windows-Tests und ein Test des Windows-Pakets bestehen. Unter Linux sind Spiegelung und Freeze auf X11, KDE Plasma 6, GNOME und Hyprland mit zwei virtuellen Monitoren geprüft, noch nicht mit einem echten Beamer. Details: [TESTREPORT.md](TESTREPORT.md).

Die sechs Entwicklungsstände haben jeweils einen eigenen Commit. Für 0.1.0 und 0.1.1 sind nur Artefakt-Nachweise erhalten; vollständige Quellstände beginnen mit 0.1.2. Die Historie wurde nachträglich importiert, ohne rückdatierte Commits. Siehe [Versionshistorie](CHANGELOG.md) und [Archivnachweise](history/README.md).

### Änderung in 0.1.5

Unter Windows wird der Mauszeiger direkt in die übertragenen Videobilder eingezeichnet. Es gibt kein zusätzliches Cursor-Fenster. Quelle und Ausgabe werden wie in der am Beamer bestätigten Version 0.1.3 platziert. Freeze hält die Pixel einschließlich Zeiger fest; Fortsetzen zeigt den aktuellen Bildschirm mit aktueller Mausposition. Auf unverändertem Desktop wird das Bild bei Mausbewegungen aktualisiert, ohne alte Zeigerspuren zu hinterlassen.

Die direkte Einzeichnung benötigt eine Bildumwandlung und CPU-Bildkopie. Im lokalen Test lagen diese Schritte einschließlich Cursor-Erfassung bei einem Median von 16,4 ms pro Bild; das ist keine Messung der gesamten Beamer-Latenz. Unter Windows wird beim Start außerdem geprüft, ob noch ein anderer BeamHold-Build läuft. Eine alte Instanz wird nicht mehr stillschweigend übernommen.

Unter Linux/X11 wird der Mauszeiger inzwischen ebenfalls eingezeichnet. Unter Wayland fordert Qt die Aufnahme ohne Zeiger an; dort ist er auf dem Beamer nicht zu sehen. Animierte Windows-Zeiger werden als statische Form dargestellt.

### Änderung in 0.1.3

Die native Fensterposition wird vor dem Anzeigen ausdrücklich auf den Beamer gesetzt. Das behebt den unter Windows am EPSON-Beamer reproduzierten Abbruch der Platzierungsprüfung in 0.1.2.

Die echte Ausgabe öffnet sich erst mit dem ersten aufgenommenen Bild. Der Bedienbildschirm darf nicht als Beamer gewählt werden; die tatsächliche Fensterplatzierung wird geprüft. Unter Windows und X11 verwendet die Ausgabe ein rahmenloses Fenster in Monitorgröße. Stoppen schließt die Ausgabe vollständig. Nach dem Anschluss eines zweiten Monitors wird dieser als Ausgabe vorgeschlagen, wenn vorher nur ein Bildschirm vorhanden war.

## Windows: aus dem Repository starten

Python 3.11 oder neuer installieren, dieses Repository klonen und im Projektordner PowerShell öffnen:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m beamhold
```

Für eine eigenständige EXE:

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm packaging/BeamHold.spec
```

Das Ergebnis liegt unter `dist/BeamHold/BeamHold.exe`. Den gesamten Ordner einschließlich `_internal` zusammenlassen. Das Repository enthält Quellcode, keine vorgefertigten Windows-Binärdateien. Informationen zu den Bibliothekslizenzen stehen in [THIRD_PARTY.md](THIRD_PARTY.md).

## Verwendung

1. HDMI anschließen und in den Anzeigeeinstellungen **Erweitern** auswählen.
2. BeamHold auf dem Laptop öffnen. In den Einstellungen unter **Laptop** und **Beamer** prüfen, ob die Bildschirme stimmen.
3. Bei Bedarf dort unter **Taste** eine andere Kombination eintragen und mit dem Haken übernehmen. Standard: **Strg+Alt+F**. Nur wenn sie neben **Standbild** steht, ist sie registriert.
4. **Live** wählen und die App minimieren. Der Beamer zeigt den Laptop-Bildschirm.
5. Shortcut drücken: **Standbild**. Erst danach zu privaten Mitschriften wechseln.
6. Zuerst zur gewünschten Präsentation zurückwechseln, dann den Shortcut nochmals drücken: **Live**.

**Demo ohne Beamer** in den Einstellungen öffnet ein bewegtes Testbild mit Uhr. Es nimmt deinen Bildschirm nicht auf. Du kannst Freeze, Fortsetzen und Schwarzbild damit testen.

**Schwarz** macht die Ausgabe schwarz. Wählst du danach **Standbild**, wird der aktuelle Bildschirm gezeigt und sofort gehalten. **Aus** beendet die Bildschirmaufnahme und schließt das Ausgabefenster. Mit den Pfeiltasten wechselst du nur den Fokus, erst Leertaste oder Enter schaltet um. Beim Beenden der App wird auch das Ausgabefenster geschlossen. Dann erscheint wieder der normale erweiterte Desktop.

## Linux: Installation für alle Distributionen

Im Quellordner, ohne Root-Rechte:

```sh
sh packaging/install-linux.sh
```

Das Skript legt BeamHold mit allen Python-Abhängigkeiten unter `~/.local/share/beamhold` ab und trägt die App ins App-Menü ein. Entfernen: `sh packaging/install-linux.sh --uninstall`. Benötigt wird Python 3.11 oder neuer. Unter Debian/Ubuntu fehlen auf schlanken Systemen eventuell:

```sh
sudo apt install python3-venv libxcb-cursor0 libegl1 libpulse0 libva-drm2 libva-x11-2
```

Aktuelle Wayland-Portale erlauben den globalen Shortcut nur Apps mit installierter `.desktop`-Datei. Beim direkten Start aus dem Quellordner fehlt sie; das Skript und die Pakete für Arch und NixOS installieren sie mit.

## Linux: Arch

Die Systempakete bevorzugen, damit Qt, FFmpeg und die Grafiktreiber zueinander passen:

```sh
sudo pacman -S --needed python pyside6 qt6-multimedia-ffmpeg qt6-wayland python-dbus-next python-xlib python-build python-installer python-setuptools python-wheel
```

Im entpackten **BeamHold-Quellordner**:

```sh
cp packaging/PKGBUILD ./PKGBUILD
makepkg -si
beamhold
```

Alternativ ohne Paketinstallation, nach Installation der Abhängigkeiten:

```sh
python -m beamhold
```

Wayland benötigt außerdem laufendes PipeWire und einen zum Desktop passenden XDG-Desktop-Portal-Dienst. Unter KDE ist das normalerweise `xdg-desktop-portal-kde`, unter GNOME `xdg-desktop-portal-gnome`. Diese Dienste gehören zur Desktop-Konfiguration; BeamHold verändert sie nicht.

## Linux: NixOS

Ein Nix-Paket und eine Flake liegen bei. Im Quellordner:

```sh
nix run .
```

Oder als Paket in einer bestehenden `configuration.nix` (Ordner vorher an einen festen Ort kopieren):

```nix
{ pkgs, ... }:
{
  environment.systemPackages = [
    (pkgs.callPackage /absoluter/pfad/zu/BeamHold {})
  ];
}
```

Bei Wayland müssen PipeWire und die Portal-Dienste für den verwendeten Desktop eingerichtet sein. Bestehende Desktop-Einstellungen weiterverwenden. Für ein KDE-System ohne bereits aktivierte Dienste ist typischerweise relevant:

```nix
services.pipewire.enable = true;
xdg.portal.enable = true;
xdg.portal.extraPortals = [ pkgs.xdg-desktop-portal-kde ];
```

Das Beispiel nur in die eigene Konfiguration integrieren, wenn es dort noch nicht durch KDE oder andere Module abgedeckt wird. Für andere Desktops den passenden Portal-Dienst verwenden. Die Flake erzeugt beim ersten Aufruf ihre `flake.lock`; diese für spätere reproduzierbare Builds aufbewahren. Der Nix-Build einschließlich der Tests läuft mit dem Kanal `nixos-unstable` durch.

## KDE, GNOME, Hyprland und andere Desktops

Die App ist nicht an KDE gebunden:

- **Windows:** `RegisterHotKey` registriert die gewählte Kombination systemweit.
- **Linux/X11:** Die Kombination wird direkt über X11 registriert. Kein Root-Zugriff nötig.
- **Linux/Wayland:** Bildschirmaufnahme über Qt, PipeWire und das ScreenCast-Portal; Shortcut über das GlobalShortcuts-Portal. Der Desktop zeigt dafür Freigabe-/Auswahldialoge. Die vom Desktop tatsächlich zugewiesene Kombination erscheint in der App.

**Es gibt keine Zusicherung für jeden beliebigen Linux-Desktop.** Der Desktop muss Bildschirmfreigabe unterstützen und die Vollbildausgabe auf dem gewählten Monitor erlauben. Qt bezeichnet seine Wayland-Bildschirmaufnahme als experimentell. Die Quelle muss dort im Systemdialog ausgewählt werden; die App kann nicht prüfen, ob du dort versehentlich den Beamer gewählt hast. Immer den Laptop auswählen.

Wenn der Desktop das GlobalShortcuts-Portal nicht unterstützt, in seinen Tastenkürzel-Einstellungen eine Kombination mit diesem Befehl verknüpfen:

```sh
beamhold --toggle
```

Bei Start aus dem Quellordner stattdessen beispielsweise:

```sh
/usr/bin/python /absoluter/pfad/zu/BeamHold/packaging/launch.py --toggle
```

Für diesen direkten Quellstart müssen die Python-/Qt-Abhängigkeiten installiert sein. Eine Desktop-Bindung kann mit `beamhold --no-hotkey` kombiniert werden, damit nicht zusätzlich die Portal-Registrierung startet.

Was das für die einzelnen Desktops bedeutet:

- **KDE Plasma 6** fragt beim ersten Start nach dem Shortcut. Mit OK bestätigen, danach gilt Strg+Alt+F überall.
- **KDE Plasma 5** vergibt die Taste nicht selbst. Sie wird einmal in den Systemeinstellungen festgelegt, danach in BeamHold erneut übernehmen.
- **GNOME 46** kennt das Portal für Shortcuts nicht. Dort `beamhold --toggle` in den Tastatureinstellungen hinterlegen.
- **Hyprland** meldet den Shortcut an, verknüpft aber keine Taste. In `hyprland.lua` ergänzen:

```lua
hl.bind("CTRL + ALT + F", hl.dsp.global("io.beamhold.BeamHold:toggle"))
```

In der älteren `hyprland.conf` lautet die Zeile `bind = CTRL ALT, F, global, io.beamhold.BeamHold:toggle`.

Weitere lokale Befehle:

```sh
beamhold --freeze   # nur einfrieren, nicht umschalten
beamhold --live     # bewusst wieder live
beamhold --black    # schwarz schalten
beamhold --status   # JSON-Status, keine Bilddaten
beamhold --show     # Steuerfenster öffnen
beamhold --quit     # App beenden, Ausgabefenster schließen
```

Die Befehle steuern nur die bereits laufende Instanz desselben Benutzers. Es wird kein TCP-Port geöffnet. Ein erneuter normaler App-Start öffnet die vorhandene Instanz.

## Verzögerung und Grenzen

BeamHold verwendet lokale Bildschirmaufnahme und direkte Videoausgabe. Es gibt keinen Netzwerkstream, Encoder oder absichtlich hinzugefügten Puffer. Neue Bilder werden in einer einzelnen Mailbox zusammengefasst, statt eine Warteschlange aufzubauen. Unter Windows und X11 wird die Aufnahme auf Qt-Versionen mit entsprechender API auf höchstens 60 FPS begrenzt, unter Wayland bestimmt der Desktop die Rate; die tatsächlich mögliche Rate hängt von Display, Desktop und Hardware ab.

Freeze hält eine eigene Pixelkopie des zuletzt an die Ausgabe übergebenen Bildes. Die Bildschirmaufnahme läuft intern weiter, sodass beim Fortsetzen direkt auf das neueste Bild gewechselt werden kann. Es werden keine Screenshots oder Videos gespeichert. Der Wert `capture_fps` in `beamhold --status` kann auf einem unveränderten Desktop auf 0 sinken; das ist je nach Aufnahmeverfahren normal.

Eine bestimmte Ende-zu-Ende-Latenz oder ein exakt zur Tastendruckzeit bereits am Beamer ausgelesenes Bild ist nicht garantiert. Windows-/Desktop-Ausgabe, GPU und Beamer haben eigene Zeitabläufe. HDMI-Signale werden nicht hardwareseitig angehalten; die App zeigt ein Standbild in einem eigenen Vollbildfenster.

- **Zwei getrennte Displays erforderlich.** Im Duplizieren-Modus können Laptop und Beamer nicht unabhängig dargestellt werden.
- **Unter Wayland fehlt der Mauszeiger auf dem Beamer.** Qt fordert die Bildschirmaufnahme dort ohne Zeiger an und bietet keine Einstellung dafür. Unter Windows und X11 zeichnet BeamHold ihn ein. Wer den Zeiger braucht, meldet sich in einer X11-Sitzung an, falls der Desktop eine anbietet.
- Audio wird nicht eingefroren oder umgeleitet. Vorhandene HDMI-Audioausgabe kann weiterlaufen.
- Aufnahmefehler schwärzen das Ausgabefenster. Displayänderungen stoppen die Aufnahme und erfordern einen Neustart der Projektion.
- Ein Absturz, das Schließen des Ausgabefensters, Sperrbildschirm, Systemdialoge oder überlagernde Fenster können den erweiterten Desktop sichtbar machen. Das ist kein Sicherheitsmechanismus für vertrauliche Daten. Vor dem ersten echten Einsatz mit unkritischen Fenstern am Beamer prüfen.
- Geschützte Videoinhalte können vom Betriebssystem als Schwarzbild geliefert werden. HDR, Skalierung, mehrere GPUs und unterschiedliche Bildschirmauflösungen benötigen Tests am Zielgerät.

## Entwicklung und Tests

Python 3.11 oder neuer, Qt/PySide6 6.8 oder neuer:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux: source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
python -m beamhold --demo
```

Windows-Paket erstellen: `packaging/build-windows.ps1` in einer Python-Umgebung ausführen. Der genaue ausgeführte Testumfang steht in **TESTREPORT.md**.

## Technische Quellen

- [Qt QScreenCapture und Plattformgrenzen](https://doc.qt.io/qt-6/qscreencapture.html)
- [XDG GlobalShortcuts](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.GlobalShortcuts.html)
- [XDG ScreenCast](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html)

Quellcode: MIT. Abhängigkeiten haben eigene Lizenzen; siehe `THIRD_PARTY.md`.

## Verwenden, verändern und weiterentwickeln

Du darfst BeamHold nach den Bedingungen der [MIT-Lizenz](LICENSE) verwenden, verändern, weitergeben und auch kommerziell nutzen. Bei Weitergabe des Codes oder wesentlicher Teile müssen der Copyright-Hinweis **Copyright (c) 2026 oberortm** und der vollständige Lizenzhinweis erhalten bleiben.

Ein zusätzlicher sichtbarer Hinweis „Based on BeamHold by oberortm“ mit Link zu diesem Repository ist willkommen, aber keine zusätzliche Lizenzpflicht. Hinweise für Beiträge stehen in [CONTRIBUTING.md](CONTRIBUTING.md).
