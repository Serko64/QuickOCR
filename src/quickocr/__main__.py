"""Einstiegspunkt.

Die Reihenfolge ist hier nicht beliebig: die DPI-Awareness muss stehen, *bevor*
das erste Qt-Objekt existiert, sonst arbeitet Qt den ganzen Prozess ueber mit
virtualisierten Koordinaten.
"""

from __future__ import annotations

import logging
import logging.handlers
import sys

from quickocr import APP_NAME, APP_ORG, APP_VERSION
from quickocr.core.config.settings import Settings, log_dir
from quickocr.platform import factory


def setup_logging(verbose: bool = False) -> None:
    log_dir().mkdir(parents=True, exist_ok=True)
    logfile = log_dir() / "quickocr.log"

    handlers: list[logging.Handler] = [
        logging.handlers.RotatingFileHandler(
            logfile, maxBytes=1_000_000, backupCount=2, encoding="utf-8"
        )
    ]
    # Ohne Konsole (pythonw.exe, .app-Bundle) ist sys.stderr None - dann waere
    # ein StreamHandler ein garantierter Absturz beim ersten Log-Aufruf.
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler(sys.stderr))

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)-28s %(message)s",
        handlers=handlers,
        force=True,
    )
    logging.getLogger("PIL").setLevel(logging.WARNING)


def main() -> int:
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    setup_logging(verbose)
    log = logging.getLogger("quickocr")
    log.info("%s %s startet auf %s", APP_NAME, APP_VERSION, sys.platform)

    # Muss vor jedem Qt-Import-Nebeneffekt passieren.
    factory.prepare_process()

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from quickocr.app import QuickOcrApp, system_tray_available
    from quickocr.ui import notify
    from quickocr.ui.icons import app_icon

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(app_icon())
    # Ohne das beendet Qt die Anwendung, sobald der letzte Dialog zugeht -
    # eine Tray-Anwendung soll aber genau dann weiterlaufen.
    app.setQuitOnLastWindowClosed(False)

    if sys.platform == "darwin":
        # Kein Dock-Symbol; die App lebt in der Menuleiste.
        app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)

    if not system_tray_available():
        notify.error_dialog(
            "Kein Infobereich",
            "Auf diesem System ist kein Infobereich (Tray) verfuegbar. "
            "QuickOCR braucht ihn fuer sein Menue.",
        )
        return 1

    settings = Settings.load()
    log.info("Einstellungen: Hotkey=%s Modell=%s Sprache=%s",
             settings.hotkey, settings.model_tier, settings.language)

    quickocr = QuickOcrApp(settings)
    quickocr.start()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
