<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="en_US">
<context>
    <name>Hotkey</name>
    <message>
        <location filename="../../src/quickocr/platform/base.py" line="74"/>
        <source>Leere Tastenkombination</source>
        <extracomment>Canonical modifier order - keeps the resulting strings stable and comparable.</extracomment>
        <translation>Empty keyboard shortcut</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/base.py" line="79"/>
        <source>Ungueltige Tastenkombination: {0}</source>
        <translation>Invalid keyboard shortcut: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/base.py" line="94"/>
        <source>Mehr als eine Haupttaste in {0}</source>
        <translation>More than one main key in {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/base.py" line="101"/>
        <source>Keine Haupttaste in {0}</source>
        <translation>No main key in {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/base.py" line="107"/>
        <source>Die Tastenkombination braucht mindestens einen Modifier</source>
        <translation>The shortcut needs at least one modifier</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/hotkey.py" line="94"/>
        <source>python-xlib ist nicht installiert: {0}</source>
        <translation>python-xlib is not installed: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/keycodes.py" line="61"/>
        <source>Modifier {0!r} gibt es unter Linux nicht</source>
        <translation>Modifier {0!r} doesn&apos;t exist on Linux</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/keycodes.py" line="86"/>
        <source>X11 kennt keinen Keysym namens {0!r}</source>
        <translation>X11 has no keysym named {0!r}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/keycodes.py" line="56"/>
        <source>Unbekannter Modifier: {0!r}</source>
        <translation>Unknown modifier: {0!r}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/keycodes.py" line="64"/>
        <source>Taste {0!r} wird unter macOS nicht unterstuetzt</source>
        <translation>Key {0!r} is not supported on macOS</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/keycodes.py" line="58"/>
        <source>Modifier {0!r} gibt es unter Windows nicht</source>
        <extracomment>Prevents a held-down hotkey from firing a flood of captures.</extracomment>
        <translation>Modifier {0!r} doesn&apos;t exist on Windows</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/keycodes.py" line="78"/>
        <source>Taste {0!r} wird unter Windows nicht unterstuetzt</source>
        <translation>Key {0!r} is not supported on Windows</translation>
    </message>
</context>
<context>
    <name>HotkeyEdit</name>
    <message>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="63"/>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="96"/>
        <source>Aendern</source>
        <extracomment>Keys that come without a character and need a readable name.</extracomment>
        <translation>Change</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="91"/>
        <source>Abbrechen</source>
        <translation>Cancel</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="92"/>
        <source>Tasten druecken ...</source>
        <translation>Press keys ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="118"/>
        <source>Mindestens einen Modifier verwenden</source>
        <translation>Use at least one modifier</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/hotkey_edit.py" line="125"/>
        <source>Diese Kombination geht nicht</source>
        <translation>This combination doesn&apos;t work</translation>
    </message>
</context>
<context>
    <name>LanguagePack</name>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="136"/>
        <source>Deutsch / Englisch / Latein</source>
        <translation>German / English / Latin</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="143"/>
        <source>Englisch</source>
        <translation>English</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="150"/>
        <source>Chinesisch + Englisch</source>
        <translation>Chinese + English</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="157"/>
        <source>Japanisch</source>
        <translation>Japanese</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="165"/>
        <source>Koreanisch</source>
        <translation>Korean</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="172"/>
        <source>Kyrillisch</source>
        <translation>Cyrillic</translation>
    </message>
</context>
<context>
    <name>LinuxHotkeyBackend</name>
    <message>
        <location filename="../../src/quickocr/platform/linux/hotkey.py" line="73"/>
        <source>Hotkey-Thread ist nicht gestartet</source>
        <translation>Hotkey thread did not start</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/hotkey.py" line="103"/>
        <source>Keine Verbindung zum X-Server: {0}. {1}</source>
        <translation>Could not connect to the X server: {0}. {1}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/hotkey.py" line="121"/>
        <source>Keine Taste fuer {0} auf diesem Layout</source>
        <translation>No key for {0} on this layout</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/hotkey.py" line="149"/>
        <source>Diese Tastenkombination ist bereits von einem anderen Programm belegt oder nicht greifbar ({0}).</source>
        <translation>This keyboard shortcut is already in use by another program or unavailable ({0}).</translation>
    </message>
</context>
<context>
    <name>MacHotkeyBackend</name>
    <message>
        <location filename="../../src/quickocr/platform/macos/hotkey.py" line="142"/>
        <source>InstallEventHandler fehlgeschlagen (Status {0})</source>
        <translation>InstallEventHandler failed (status {0})</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/hotkey.py" line="159"/>
        <source>Diese Tastenkombination ist bereits vom System oder einem anderen Programm belegt (Status {0}).</source>
        <translation>This keyboard shortcut is already in use by the system or another program (status {0}).</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/hotkey.py" line="170"/>
        <source>pyobjc (AppKit) fehlt: {0}</source>
        <translation>pyobjc (AppKit) is missing: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/hotkey.py" line="187"/>
        <source>Der Hotkey konnte nicht registriert werden. Erlaube QuickOCR unter Systemeinstellungen &gt; Datenschutz &amp; Sicherheit &gt; Bedienungshilfen, Tastatureingaben mitzulesen.</source>
        <translation>The hotkey could not be registered. Allow QuickOCR under System Settings &gt; Privacy &amp; Security &gt; Accessibility to monitor keyboard input.</translation>
    </message>
</context>
<context>
    <name>Main</name>
    <message>
        <location filename="../../src/quickocr/__main__.py" line="80"/>
        <source>Kein Infobereich</source>
        <translation>No system tray</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/__main__.py" line="81"/>
        <source>Auf diesem System ist kein Infobereich (Tray) verfuegbar. QuickOCR braucht ihn fuer sein Menue.</source>
        <translation>No system tray is available on this system. QuickOCR needs it for its menu.</translation>
    </message>
</context>
<context>
    <name>ModelRegistry</name>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="274"/>
        <source>{0} wird von PP-OCRv6 nicht unterstuetzt - es wird PP-OCRv5 verwendet.</source>
        <translation>{0} is not supported by PP-OCRv6 - using PP-OCRv5 instead.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="282"/>
        <source>{0} braucht mindestens die Stufe &apos;small&apos; - die Modellgroesse wurde angehoben.</source>
        <translation>{0} needs at least the &apos;small&apos; tier - the model size was increased.</translation>
    </message>
</context>
<context>
    <name>ModelTier</name>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="92"/>
        <source>Schnell</source>
        <extracomment>Language code for PP-OCRv6 (a single multilingual model); None = not supported Language codes for PP-OCRv5 (separate recognizer per script) PP-OCRv6 tiny can&apos;t do Japanese - bump the tier instead of failing</extracomment>
        <translation>Fast</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="93"/>
        <source>PP-OCRv6 tiny - fuer klare, grosse Schrift. ~0,5 s</source>
        <translation>PP-OCRv6 tiny - for clear, large text. ~0.5 s</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="104"/>
        <source>Ausgewogen (empfohlen)</source>
        <translation>Balanced (recommended)</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="105"/>
        <source>PP-OCRv6 small - bestes Verhaeltnis aus Tempo und Genauigkeit. ~1,5 s</source>
        <translation>PP-OCRv6 small - best balance of speed and accuracy. ~1.5 s</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="117"/>
        <source>Genau (langsam)</source>
        <translation>Accurate (slow)</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/models.py" line="118"/>
        <source>PP-OCRv5 server-Detektion - hoechster Recall bei dichtem oder unsauberem Text, dafuer deutlich langsamer. ~8-10 s</source>
        <translation>PP-OCRv5 server detection - highest recall on dense or messy text, but noticeably slower. ~8-10 s</translation>
    </message>
</context>
<context>
    <name>Notify</name>
    <message>
        <location filename="../../src/quickocr/ui/notify.py" line="65"/>
        <source>Abbrechen</source>
        <translation>Cancel</translation>
    </message>
</context>
<context>
    <name>OcrEngine</name>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="146"/>
        <source>Lade OCR-Modell herunter ({0}) ...</source>
        <extracomment>Bounding box as 4 points (x, y) in the OCR call&apos;s image</extracomment>
        <translation>Downloading OCR model ({0}) ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="151"/>
        <source>OCR-Modell wird initialisiert ...</source>
        <translation>Initializing OCR model ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="159"/>
        <source>rapidocr ist nicht installiert: {0}</source>
        <translation>rapidocr is not installed: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="185"/>
        <source>OCR-Modell bereit.</source>
        <translation>OCR model ready.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="219"/>
        <source>Das OCR-Modell konnte nicht heruntergeladen werden. Pruefe die Internetverbindung - der Download ist nur beim ersten Start noetig, danach arbeitet QuickOCR vollstaendig offline.</source>
        <translation>The OCR model could not be downloaded. Check your internet connection - the download is only needed on first launch, after that QuickOCR works fully offline.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="226"/>
        <source>Die heruntergeladene Modelldatei ist beschaedigt. Loesche den Ordner {0} und starte QuickOCR neu.</source>
        <translation>The downloaded model file is corrupted. Delete the folder {0} and restart QuickOCR.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="231"/>
        <source>OCR-Modell konnte nicht geladen werden: {0}</source>
        <translation>OCR model could not be loaded: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/engine.py" line="250"/>
        <source>OCR fehlgeschlagen: {0}</source>
        <translation>OCR failed: {0}</translation>
    </message>
</context>
<context>
    <name>Permissions</name>
    <message>
        <location filename="../../src/quickocr/platform/linux/permissions.py" line="33"/>
        <source>QuickOCR braucht X11 fuer die Bildschirmaufnahme.

{0}</source>
        <translation>QuickOCR needs X11 for screen capture.

{0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/permissions.py" line="39"/>
        <source>Der aufgenommene Bereich ist schwarz. Unter X11 deutet das meist auf ein Fenster mit eigener GPU-Ueberlagerung hin (z.B. manche Videoplayer oder Spiele mit VDPAU/VA-API-Overlay), das sich nicht auf normalem Weg mitaufnehmen laesst.

Laeuft die Sitzung ueber XWayland, kann das auch an der Wayland-Kompatibilitaetsschicht liegen - eine echte X11-Sitzung ist dann zuverlaessiger.</source>
        <translation>The captured area is black. Under X11 this usually points to a window with its own GPU overlay (e.g. some video players or games using VDPAU/VA-API overlay) that can&apos;t be captured the normal way.

If the session runs over XWayland, this can also be caused by the Wayland compatibility layer - a real X11 session is more reliable in that case.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/linux/permissions.py" line="49"/>
        <source>Unter Linux (X11) sind keine zusaetzlichen Berechtigungen noetig.</source>
        <translation>No additional permissions are needed on Linux (X11).</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/permissions.py" line="78"/>
        <source>QuickOCR braucht die Berechtigung zur Bildschirmaufnahme, um den ausgewaehlten Bereich lesen zu koennen.

Systemeinstellungen &gt; Datenschutz &amp; Sicherheit &gt; Bildschirmaufnahme &gt; QuickOCR aktivieren.

Danach muss QuickOCR einmal neu gestartet werden - macOS uebernimmt die Aenderung erst beim naechsten Start.

Die Aufnahme bleibt auf diesem Rechner: die Texterkennung laeuft vollstaendig lokal, es wird nichts hochgeladen.</source>
        <translation>QuickOCR needs screen recording permission to read the selected area.

Enable it under System Settings &gt; Privacy &amp; Security &gt; Screen Recording &gt; QuickOCR.

QuickOCR then needs to be restarted once - macOS only applies the change on the next launch.

The capture stays on this machine: text recognition runs fully locally, nothing is uploaded.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/macos/permissions.py" line="90"/>
        <source>Fuer diese Tastenkombination braucht QuickOCR die Bedienungshilfen-Berechtigung.

Systemeinstellungen &gt; Datenschutz &amp; Sicherheit &gt; Bedienungshilfen &gt; QuickOCR aktivieren.

Tipp: Die meisten Kombinationen funktionieren auch ohne diese Berechtigung - probiere eine andere, wenn du sie nicht erteilen moechtest.</source>
        <translation>This keyboard shortcut requires QuickOCR to have Accessibility permission.

Enable it under System Settings &gt; Privacy &amp; Security &gt; Accessibility &gt; QuickOCR.

Tip: most combinations work fine without this permission - try a different one if you&apos;d rather not grant it.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/permissions.py" line="33"/>
        <source>Der aufgenommene Bereich ist schwarz. Einzelne Programme (z.B. Videodienste oder Passwortmanager) verbieten es dem System ausdruecklich, ihre Fenster aufzunehmen - daran kann QuickOCR nichts aendern.</source>
        <translation>The captured area is black. Some programs (e.g. video services or password managers) explicitly forbid the system from capturing their windows - QuickOCR can&apos;t do anything about that.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/permissions.py" line="40"/>
        <source>Unter Windows sind keine zusaetzlichen Berechtigungen noetig.</source>
        <translation>No additional permissions are needed on Windows.</translation>
    </message>
</context>
<context>
    <name>QuickOcrApp</name>
    <message>
        <location filename="../../src/quickocr/app.py" line="164"/>
        <source>Bereit</source>
        <translation>Ready</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="184"/>
        <source>{0} laeuft</source>
        <translation>{0} is running</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="185"/>
        <source>{0} druecken, um Text vom Bildschirm zu erfassen.</source>
        <translation>Press {0} to capture text from the screen.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="204"/>
        <source>Berechtigung fehlt</source>
        <translation>Permission missing</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="206"/>
        <source>Systemeinstellungen oeffnen</source>
        <translation>Open System Settings</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="207"/>
        <source>Spaeter</source>
        <translation>Later</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="218"/>
        <source>Eine Erkennung laeuft noch - kurz warten.</source>
        <translation>A recognition is still running - please wait a moment.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="229"/>
        <source>Kein Bildschirm</source>
        <translation>No screen</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="229"/>
        <source>Es wurde kein Bildschirm gefunden.</source>
        <translation>No screen was found.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="238"/>
        <location filename="../../src/quickocr/app.py" line="246"/>
        <source>Aufnahme fehlgeschlagen</source>
        <translation>Capture failed</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="239"/>
        <source>Der Bildschirm konnte nicht aufgenommen werden.</source>
        <translation>The screen could not be captured.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="247"/>
        <source>Es konnte kein Bildschirminhalt aufgenommen werden.</source>
        <translation>No screen content could be captured.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="251"/>
        <source>Bereich auswaehlen ...</source>
        <translation>Select area ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="264"/>
        <source>Der ausgewaehlte Bereich war leer.</source>
        <translation>The selected area was empty.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="277"/>
        <source>Bereich nicht lesbar</source>
        <translation>Area not readable</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="278"/>
        <source>Der aufgenommene Bereich ist vollstaendig schwarz.</source>
        <translation>The captured area is completely black.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="284"/>
        <source>Text wird erkannt ...</source>
        <translation>Recognizing text ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="300"/>
        <source>In diesem Bereich wurde kein Text gefunden. Versuche einen groesseren Ausschnitt oder ein genaueres Modell.</source>
        <translation>No text was found in this area. Try a larger selection or a more accurate model.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="320"/>
        <source>{0} Zeichen erkannt - ueber das Menue kopierbar.</source>
        <translation>{0} characters recognized - copyable from the menu.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="327"/>
        <source>Text kopiert  ({0} ms)</source>
        <translation>Text copied  ({0} ms)</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="328"/>
        <source>{0} Zeichen in der Zwischenablage.</source>
        <translation>{0} characters in the clipboard.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="334"/>
        <source>Texterkennung fehlgeschlagen</source>
        <translation>Text recognition failed</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="338"/>
        <source>Letztes Ergebnis erneut kopiert.</source>
        <translation>Last result copied again.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="370"/>
        <source>Einstellungen nicht gespeichert</source>
        <translation>Settings not saved</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="372"/>
        <source>Die Einstellungen konnten nicht auf die Festplatte geschrieben werden. Sie gelten bis zum Beenden von QuickOCR.</source>
        <translation>The settings could not be written to disk. They remain in effect until QuickOCR is closed.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="393"/>
        <source>Modell: {0}</source>
        <translation>Model: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="414"/>
        <source>Tastenkombination nicht verfuegbar</source>
        <translation>Keyboard shortcut unavailable</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="415"/>
        <source>{0}: {1}</source>
        <translation>{0}: {1}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="425"/>
        <source>Neue Tastenkombination: {0}</source>
        <translation>New keyboard shortcut: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="434"/>
        <source>Autostart nicht aenderbar</source>
        <translation>Could not change autostart</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="435"/>
        <source>Der Autostart-Eintrag konnte nicht angelegt bzw. entfernt werden.</source>
        <translation>The autostart entry could not be created or removed.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="441"/>
        <source>Modell-Cache loeschen</source>
        <translation>Clear model cache</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="443"/>
        <source>Alle heruntergeladenen OCR-Modelle werden entfernt. Beim naechsten Erfassen laedt QuickOCR sie erneut herunter - dafuer ist einmalig eine Internetverbindung noetig.</source>
        <translation>All downloaded OCR models will be removed. QuickOCR will download them again the next time you capture - this needs an internet connection once.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="447"/>
        <source>Loeschen</source>
        <translation>Delete</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/app.py" line="453"/>
        <source>{0} Dateien aus dem Cache entfernt.</source>
        <translation>{0} files removed from the cache.</translation>
    </message>
</context>
<context>
    <name>Session</name>
    <message>
        <location filename="../../src/quickocr/platform/linux/session.py" line="32"/>
        <source>Diese Funktion braucht X11. Unter Wayland gibt es dafuer keine allgemeine Schnittstelle, die eine gewoehnliche Anwendung nutzen koennte - das ist eine bewusste Design-Entscheidung von Wayland, keine fehlende Funktion von QuickOCR.

Falls verfuegbar, in den Anmeldeoptionen deines Login-Managers eine Sitzung mit &quot;X11&quot; oder &quot;Xorg&quot; im Namen waehlen (nicht &quot;Wayland&quot;).</source>
        <translation>This feature requires X11. Wayland doesn&apos;t offer a general-purpose interface an ordinary application could use for it - that&apos;s a deliberate design decision by Wayland, not a missing QuickOCR feature.

If available, choose a session with &quot;X11&quot; or &quot;Xorg&quot; in the name (not &quot;Wayland&quot;) in your login manager&apos;s session options.</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="54"/>
        <source>{0} - Einstellungen</source>
        <translation>{0} - Settings</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="59"/>
        <source>Allgemein</source>
        <translation>General</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="60"/>
        <source>Texterkennung</source>
        <translation>Text Recognition</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="61"/>
        <source>Erweitert</source>
        <translation>Advanced</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="62"/>
        <source>Ueber</source>
        <translation>About</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="67"/>
        <source>Speichern</source>
        <translation>Save</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="68"/>
        <source>Abbrechen</source>
        <translation>Cancel</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="83"/>
        <source>Tastenkombination</source>
        <translation>Keyboard shortcut</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="85"/>
        <source>Wirkt systemweit, auch wenn QuickOCR im Hintergrund laeuft.</source>
        <translation>Works system-wide, even while QuickOCR runs in the background.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="89"/>
        <source>Erkannten Text automatisch in die Zwischenablage kopieren</source>
        <translation>Automatically copy recognized text to the clipboard</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="94"/>
        <source>Benachrichtigung nach erfolgreicher Erkennung</source>
        <translation>Notify after successful recognition</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="98"/>
        <source>QuickOCR beim Anmelden starten</source>
        <translation>Start QuickOCR at login</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="103"/>
        <source>Deutsch</source>
        <translation>German</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="104"/>
        <source>Englisch</source>
        <translation>English</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="108"/>
        <source>Oberflaechensprache</source>
        <translation>Interface language</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="111"/>
        <source>Wird erst nach einem Neustart von QuickOCR wirksam.</source>
        <translation>Takes effect only after restarting QuickOCR.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="125"/>
        <source>Modell</source>
        <translation>Model</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="135"/>
        <source>Sprache</source>
        <translation>Language</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="138"/>
        <source>Automatisch (empfohlen)</source>
        <translation>Automatic (recommended)</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="139"/>
        <source>Aus</source>
        <translation>Off</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="140"/>
        <source>Immer alle Schritte</source>
        <translation>Always all steps</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="144"/>
        <source>Bildaufbereitung</source>
        <translation>Image preprocessing</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="149"/>
        <source>Automatisch skaliert kleine Schrift hoch und hebt den Kontrast nur dann an, wenn die Vorlage es braucht.</source>
        <translation>Automatic upscales small text and boosts contrast only when the source needs it.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="156"/>
        <source>Intelligent (Absaetze zusammenfassen)</source>
        <translation>Smart (merge paragraphs)</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="157"/>
        <source>Zeilen originalgetreu behalten</source>
        <translation>Keep lines as-is</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="158"/>
        <source>Alles in eine Zeile</source>
        <translation>Everything on one line</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="162"/>
        <source>Zeilenumbrueche</source>
        <translation>Line breaks</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="171"/>
        <source>Modell beim Start vorladen</source>
        <translation>Preload model at startup</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="178"/>
        <source>Macht die erste Erkennung genauso schnell wie jede weitere, belegt dafuer dauerhaft etwas Arbeitsspeicher.</source>
        <translation>Makes the first recognition as fast as every other one, at the cost of a bit of memory used at all times.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="185"/>
        <source>Automatisch</source>
        <translation>Automatic</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="186"/>
        <source>Nur CPU</source>
        <translation>CPU only</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="187"/>
        <source>GPU bevorzugen</source>
        <translation>Prefer GPU</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="191"/>
        <source>Berechnung</source>
        <translation>Computation</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="193"/>
        <source>Modell-Cache loeschen</source>
        <translation>Clear model cache</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="196"/>
        <source>Cache: {0}</source>
        <translation>Cache: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="197"/>
        <source>Einstellungen: {0}</source>
        <translation>Settings: {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="212"/>
        <source>Bildschirmtext erkennen und in die Zwischenablage kopieren.

Die Texterkennung laeuft vollstaendig lokal auf diesem Geraet. Es werden keine Screenshots und keine Texte an einen Server gesendet - nach dem einmaligen Modell-Download arbeitet QuickOCR komplett offline.

Modelle: PaddleOCR (PP-OCRv5 / PP-OCRv6) im ONNX-Format, ausgefuehrt mit ONNX Runtime. Lizenz Apache 2.0.

QuickOCR selbst steht ebenfalls unter der Apache-2.0-Lizenz.</source>
        <translation>Recognize on-screen text and copy it to the clipboard.

Text recognition runs entirely locally on this device. No screenshots or text are sent to any server - after the one-time model download, QuickOCR works completely offline.

Models: PaddleOCR (PP-OCRv5 / PP-OCRv6) in ONNX format, run with ONNX Runtime. License: Apache 2.0.

QuickOCR itself is also licensed under Apache 2.0.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="238"/>
        <source>Hinweis:</source>
        <translation>Note:</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/settings/dialog.py" line="247"/>
        <source>Tastenkombination ungueltig: {0}</source>
        <translation>Invalid keyboard shortcut: {0}</translation>
    </message>
</context>
<context>
    <name>TrayMenu</name>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="55"/>
        <source>Text erfassen</source>
        <translation>Capture Text</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="59"/>
        <location filename="../../src/quickocr/ui/tray.py" line="138"/>
        <source>Letztes Ergebnis erneut kopieren</source>
        <translation>Copy Last Result Again</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="66"/>
        <source>Modell</source>
        <translation>Model</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="78"/>
        <source>Sprache</source>
        <translation>Language</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="91"/>
        <source>Einstellungen ...</source>
        <translation>Settings ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="101"/>
        <source>{0} beenden</source>
        <translation>Quit {0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="116"/>
        <source>Text erfassen	{0}</source>
        <translation>Capture Text	{0}</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/ui/tray.py" line="137"/>
        <source>Letztes Ergebnis erneut kopieren  ({0}…)</source>
        <translation>Copy Last Result Again  ({0}…)</translation>
    </message>
</context>
<context>
    <name>WindowsHotkeyBackend</name>
    <message>
        <location filename="../../src/quickocr/platform/windows/hotkey.py" line="81"/>
        <source>Hotkey-Thread ist nicht gestartet</source>
        <extracomment>Custom message used to cleanly wake and stop the thread.</extracomment>
        <translation>Hotkey thread did not start</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/hotkey.py" line="125"/>
        <source>Diese Tastenkombination ist bereits von einem anderen Programm belegt. Waehle in den Einstellungen eine andere.</source>
        <translation>This keyboard shortcut is already in use by another program. Choose a different one in Settings.</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/platform/windows/hotkey.py" line="130"/>
        <source>Der Hotkey konnte nicht registriert werden (Windows-Fehler {0}).</source>
        <translation>The hotkey could not be registered (Windows error {0}).</translation>
    </message>
</context>
<context>
    <name>_ScreenOverlay</name>
    <message>
        <location filename="../../src/quickocr/ui/overlay/selector.py" line="169"/>
        <source>Bereich aufziehen  ·  Esc oder Rechtsklick bricht ab</source>
        <extracomment>Anything smaller than this is most likely a stray click, not an area.</extracomment>
        <translation>Drag to select an area  ·  Esc or right-click to cancel</translation>
    </message>
</context>
<context>
    <name>_Worker</name>
    <message>
        <location filename="../../src/quickocr/core/ocr/worker.py" line="51"/>
        <source>OCR-Modell wird geladen ...</source>
        <translation>Loading OCR model ...</translation>
    </message>
    <message>
        <location filename="../../src/quickocr/core/ocr/worker.py" line="60"/>
        <source>Unerwarteter Fehler bei der Texterkennung: {0}</source>
        <translation>Unexpected error during text recognition: {0}</translation>
    </message>
</context>
</TS>
