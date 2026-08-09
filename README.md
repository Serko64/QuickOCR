# QuickOCR

Bildschirmtext markieren und sofort in der Zwischenablage haben — als lokale
Alternative zu TextSniper, für Windows, macOS und Linux (X11).

```
Hotkey  →  Bereich aufziehen  →  OCR  →  Text im Clipboard
```

Die Texterkennung läuft **vollständig auf dem Gerät**. Nach dem einmaligen
Modell-Download (~15 MB) arbeitet QuickOCR komplett offline; es werden weder
Screenshots noch erkannte Texte an einen Server gesendet.

---

## Installation

### Windows 10/11

`QuickOCR-1.0.0-Setup.exe` ausführen. Die Installation ins Benutzerprofil
braucht keine Administratorrechte.

Standard-Hotkey: **Ctrl + Shift + X**

### macOS 11+

`QuickOCR-1.0.0.dmg` öffnen und QuickOCR nach *Programme* ziehen.

Standard-Hotkey: **⌘ ⇧ X**

Beim ersten Start fragt macOS nach der Berechtigung **Bildschirmaufnahme**:

> Systemeinstellungen → Datenschutz & Sicherheit → Bildschirmaufnahme → QuickOCR

Danach QuickOCR **einmal neu starten** — macOS übernimmt die Änderung erst beim
nächsten Programmstart. Ohne diese Berechtigung nimmt das System nur den
Schreibtischhintergrund auf; die Erkennung findet dann einfach nichts.

Eine Berechtigung für *Bedienungshilfen* ist normalerweise **nicht** nötig:
QuickOCR registriert den Hotkey über Carbon, das ohne diese Freigabe auskommt.
Nur wenn eine Kombination dort abgelehnt wird, weicht die App auf einen
Mechanismus aus, der die Freigabe braucht — und erklärt das dann.

### Linux (X11)

```bash
tar xzf QuickOCR-1.0.0-linux-x86_64.tar.gz
cd QuickOCR-1.0.0-linux-x86_64
./install.sh
```

Installiert ohne Root-Rechte nach `~/.local/share/quickocr`, verlinkt nach
`~/.local/bin/QuickOCR` und trägt QuickOCR ins Anwendungsmenü ein. Falls
`appimagetool` beim Bauen vorhanden war, gibt es zusätzlich eine `.AppImage`.

Standard-Hotkey: **Ctrl + Shift + X**

**Nur X11 wird unterstützt, kein Wayland.** Wayland-Kompositoren bieten
gewöhnlichen Anwendungen bewusst keine allgemeine Schnittstelle für
systemweite Tastenkürzel oder direkten Bildschirmzugriff — das ist Teil von
Waylands Sicherheitsmodell, keine fehlende Funktion von QuickOCR. Unter
GNOME/KDE mit Wayland-Sitzung: beim Anmelden eine Sitzung mit „X11“ oder
„Xorg“ im Namen wählen. QuickOCR erkennt eine Wayland-Sitzung selbst und zeigt
dann eine erklärende Meldung statt eines stillen Fehlschlags.

---

## Bedienung

1. Hotkey drücken — der Bildschirm friert ein und dunkelt ab.
2. Mit der Maus ein Rechteck über den Text ziehen.
3. Loslassen. Der erkannte Text liegt in der Zwischenablage.

`Esc` oder Rechtsklick bricht ab. Ein Doppelklick auf das Symbol im Infobereich
startet ebenfalls eine Aufnahme.

Die Auswahl darf über Monitorgrenzen hinweg gezogen werden, auch bei
unterschiedlichen Auflösungen und Skalierungen.

---

## Modelle

| Stufe | Modell | Dauer¹ | Wofür |
|---|---|---|---|
| Schnell | PP-OCRv6 tiny | ~0,5 s | klare, große Schrift |
| **Ausgewogen** (Standard) | PP-OCRv6 small | ~1,5–2 s | Normalfall |
| Genau | PP-OCRv5 server-Detektion | ~8–10 s | dichter oder unsauberer Text |

¹ gemessen auf einem 6-Kern-Notebook, reine CPU, ohne GPU.

Sprachen: Deutsch/Englisch/Latein (Standard), Chinesisch, Japanisch,
Koreanisch, Kyrillisch. Nicht von PP-OCRv6 abgedeckte Schriftsysteme wechseln
automatisch auf PP-OCRv5 und melden das im Einstellungsdialog.

Alle Modelle sind PaddleOCR-Modelle im ONNX-Format unter **Apache 2.0** —
kommerzielle Nutzung ist damit zulässig. Ausgeführt werden sie mit ONNX Runtime
(MIT) über RapidOCR (Apache 2.0).

Der Download passiert beim ersten Bedarf und landet in:

* Windows: `%LOCALAPPDATA%\QuickOCR\Cache\models`
* macOS: `~/Library/Caches/QuickOCR/models`
* Linux: `~/.cache/QuickOCR/models`

Danach wird nur noch aus diesem Cache geladen.

---

## Einstellungen

Über das Symbol im Infobereich bzw. in der Menüleiste erreichbar:

* Tastenkombination (per Tastendruck aufnehmbar)
* Modellstufe und Sprache
* Bildaufbereitung: automatisch / aus / alle Schritte erzwingen
* Umgang mit Zeilenumbrüchen: intelligent / originalgetreu / eine Zeile
* automatisches Kopieren, Benachrichtigungen
* Start beim Anmelden
* Berechnung: automatisch / nur CPU / GPU bevorzugen

Gespeichert wird als lesbares JSON:

* Windows: `%APPDATA%\QuickOCR\settings.json`
* macOS: `~/Library/Application Support/QuickOCR/settings.json`
* Linux: `~/.config/QuickOCR/settings.json`

Protokoll unter `%LOCALAPPDATA%\QuickOCR\Logs`, `~/Library/Logs/QuickOCR`
bzw. `~/.local/state/QuickOCR/log/`.

---

## Aus dem Quellcode starten

```bash
# Windows
py -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m quickocr

# macOS / Linux (X11)
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m quickocr
```

Mit `--verbose` schreibt QuickOCR ausführlich ins Protokoll.

### Tests

```bash
pytest                    # alles, inkl. echter OCR (lädt beim ersten Mal das Modell)
pytest -m "not slow"      # ohne Modell-Download
```

---

## Bauen

### Windows

```powershell
.\packaging\windows\build.ps1
```

Erzeugt `dist\QuickOCR\` (~310 MB entpackt) und, falls
[Inno Setup](https://jrsoftware.org/isdl.php) installiert ist, zusätzlich
`dist\QuickOCR-1.0.0-Setup.exe`.

### macOS

```bash
# Nur bauen (läuft auf dem eigenen Rechner, Gatekeeper blockiert auf fremden)
./packaging/macos/build.sh

# Signiert bauen
SIGN_IDENTITY="Developer ID Application: Dein Name (TEAMID)" \
  ./packaging/macos/build.sh

# Anschließend notarisieren
export APPLE_ID="du@example.com"
export APPLE_TEAM_ID="ABCDE12345"
export APPLE_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"
./packaging/macos/notarize.sh
```

Die App läuft mit **Hardened Runtime, aber ohne App Sandbox** — die Sandbox
erlaubt weder systemweite Carbon-Hotkeys noch den Aufruf von
`/usr/sbin/screencapture`. Für Direktvertrieb außerhalb des App Store ist
Signatur + Notarisierung der richtige Weg.

### Linux

```bash
./packaging/linux/build.sh
```

Erzeugt `dist/QuickOCR/`, ein Release-Tarball
`dist/QuickOCR-1.0.0-linux-<arch>.tar.gz` (enthält `install.sh`) und, falls
[`appimagetool`](https://github.com/AppImage/AppImageKit/releases) im `PATH`
liegt, zusätzlich eine `.AppImage`.

---

## Architektur

```
src/quickocr/
├── core/                  plattformunabhängig, Qt-frei wo möglich
│   ├── ocr/               Engine, Modell-Registry, Worker-Thread, Textaufbau
│   ├── preprocessing/     Auto-Bildaufbereitung
│   ├── clipboard/         Zwischenablage
│   ├── config/            Einstellungen
│   └── geometry.py        Multi-Monitor-Koordinaten (logisch ↔ physisch)
├── platform/              Betriebssystem-Spezifika hinter Protokollen
│   ├── windows/           RegisterHotKey, BitBlt, Registry-Autostart, DPI
│   ├── macos/             Carbon-Hotkey, Quartz-Capture, TCC, LaunchAgent
│   └── linux/             XGrabKey (X11), mss-Capture, XDG-Autostart
├── ui/                    Overlay, Tray/Menüleiste, Einstellungen
└── app.py                 verdrahtet alles
```

Drei Entscheidungen, die den Rest erklären:

**Erst aufnehmen, dann Overlay zeigen.** Das Overlay zeigt ein eingefrorenes
Bild statt des Live-Bildschirms. Dadurch fotografiert es sich nicht selbst, es
gibt keine Race-Condition mit Animationen, und es wird nur einmal aufgenommen.

**Ein Buffer pro Monitor, nicht einer für den ganzen Desktop.** Bei gemischtem
DPI gibt es kein gemeinsames Pixelraster, in dem die Monitore verzerrungsfrei
nebeneinander lägen. Umgerechnet wird über das gemessene Verhältnis
`Buffergröße / logische Größe` — nicht über den angenommenen Skalierungsfaktor,
der bei 125 % und 150 % durch Rundung danebenliegt.

**Bildaufbereitung nur, wenn sie messbar hilft.** Eine Messreihe an deutschem
Text zeigte: unter ~6 px x-Höhe bringt zweifaches Upscaling echte Gewinne
(0,957 → 0,984), darüber liest das Modell ohnehin fehlerfrei, und dreifaches
Upscaling macht das Ergebnis durchgehend **schlechter**. Thresholding ist
bewusst nicht Teil der Pipeline: es zerstört das Antialiasing, aus dem PP-OCR
bei kleiner Schrift einen Großteil seiner Information zieht.

---

## Bekannte Grenzen

* **Windows:** Fenster, die sich per `WDA_EXCLUDEFROMCAPTURE` gegen Aufnahme
  schützen (manche Videodienste, Passwortmanager), erscheinen schwarz. QuickOCR
  erkennt das und sagt es, kann es aber nicht umgehen.
* **macOS:** Carbon-Hotkeys arbeiten mit physischen Tastenpositionen des
  US-Layouts. Auf einer deutschen Tastatur liegen Y und Z dadurch vertauscht —
  das betrifft alle Programme gleichermaßen.
* **Linux:** Nur X11. Unter Wayland fehlt Anwendungen grundsätzlich die
  Schnittstelle für systemweite Hotkeys und direkten Bildschirmzugriff — das
  ist Wayland-Design, keine QuickOCR-Einschränkung. QuickOCR erkennt die
  Sitzungsart und erklärt das, statt still zu scheitern. Fraktioniertes
  Mischskalieren über mehrere Monitore ist unter X11 grundsätzlich unschärfer
  abgesichert als unter Windows/macOS, da X11 dafür keine verlässliche
  Quelle bereitstellt.
* Die Stufe *Genau* braucht rund 8–10 Sekunden. Sie ist für schwierige Vorlagen
  gedacht, nicht für den Alltag.

---

## Lizenz

Apache 2.0 — siehe [LICENSE](LICENSE).
