"""Entry point.

The order here isn't arbitrary: DPI awareness must be set *before* the first
Qt object exists, otherwise Qt runs the whole process with virtualized
coordinates.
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
    # Without a console (pythonw.exe, .app bundle), sys.stderr is None - a
    # StreamHandler would then be a guaranteed crash on the first log call.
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
    log.info("%s %s starting on %s", APP_NAME, APP_VERSION, sys.platform)

    # Must happen before any Qt import side effects.
    factory.prepare_process()

    from PySide6.QtCore import QCoreApplication, Qt
    from PySide6.QtWidgets import QApplication

    from quickocr.app import QuickOcrApp, system_tray_available
    from quickocr.ui import notify
    from quickocr.ui.icons import app_icon, assets_root

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(app_icon())
    # Without this, Qt quits the app as soon as the last dialog closes -
    # a tray app should keep running at that point.
    app.setQuitOnLastWindowClosed(False)

    if sys.platform == "darwin":
        # No dock icon; the app lives in the menu bar.
        app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)

    settings = Settings.load()
    log.info("Settings: hotkey=%s model=%s language=%s",
             settings.hotkey, settings.model_tier, settings.language)

    load_translator(app, settings.ui_language, assets_root())

    if not system_tray_available():
        notify.error_dialog(
            QCoreApplication.translate("Main", "Kein Infobereich"),
            QCoreApplication.translate(
                "Main",
                "Auf diesem System ist kein Infobereich (Tray) verfuegbar. "
                "QuickOCR braucht ihn fuer sein Menue.",
            ),
        )
        return 1

    quickocr = QuickOcrApp(settings)
    quickocr.start()

    return app.exec()


def load_translator(app, ui_language: str, assets_root_path) -> None:
    """Load the translation for the UI language.

    German is the code's own source language - without a loaded translator,
    Qt automatically shows exactly that text, so loading one for "de" is
    neither needed nor useful. A language change only takes effect after a
    restart (see the hint text in the settings dialog): Qt doesn't
    retranslate already-built widgets automatically, and retrofitting every
    open window would be extra, error-prone effort with no real benefit for
    a tray app.
    """
    if ui_language == "de":
        return

    from PySide6.QtCore import QTranslator

    translator = QTranslator(app)
    qm_path = assets_root_path / "i18n"
    if translator.load(f"quickocr_{ui_language}", str(qm_path)):
        app.installTranslator(translator)
        logging.getLogger("quickocr").info("Translation loaded: %s", ui_language)
    else:
        logging.getLogger("quickocr").warning(
            "Translation for %r not found under %s", ui_language, qm_path
        )


if __name__ == "__main__":
    sys.exit(main())
