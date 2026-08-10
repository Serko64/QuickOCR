"""Update and compile translations after code changes.

    python packaging/update_translations.py

Does two things:

1. ``pyside6-lupdate`` rescans `src/` and adds new `tr()` /
   `QCoreApplication.translate()` / `QT_TRANSLATE_NOOP()` calls to
   `assets/i18n/quickocr_en.ts`. Already-translated entries are preserved
   (lupdate merges - it never overwrites an existing `<translation>`);
   removed source texts are marked *obsolete* instead of deleted.
2. ``pyside6-lrelease`` compiles the `.ts` file into the `.qm` binary that
   `__main__.py` loads at runtime.

After running, check `assets/i18n/quickocr_en.ts` for new, still-untranslated
entries (`<translation type="unfinished">`) and fill them in - easiest with
Qt Linguist (``pyside6-linguist assets/i18n/quickocr_en.ts``) or by hand in
the XML file, then rerun this script to recompile.

IMPORTANT: `pyside6-lupdate` extracts translations by scanning the source
code for text patterns, not by executing it. Both the context *and* the
source text need to be literals directly in a recognized call
(``self.tr("...")``, ``QCoreApplication.translate("Context", "...")``,
``QT_TRANSLATE_NOOP("Context", "...")``) - custom wrapper functions or a
variable as context are not recognized.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TS_FILE = ROOT / "assets" / "i18n" / "quickocr_en.ts"
QM_FILE = TS_FILE.with_suffix(".qm")


def _tool(name: str) -> str:
    venv_exe = ROOT / ".venv" / "Scripts" / f"{name}.exe"
    if venv_exe.exists():
        return str(venv_exe)
    venv_exe_unix = ROOT / ".venv" / "bin" / name
    if venv_exe_unix.exists():
        return str(venv_exe_unix)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"{name} not found - is PySide6 installed?")


def main() -> int:
    TS_FILE.parent.mkdir(parents=True, exist_ok=True)

    lupdate = _tool("pyside6-lupdate")
    print("==> Extracting/updating source texts")
    subprocess.run(
        [lupdate, "-extensions", "py", str(SRC), "-ts", str(TS_FILE)],
        check=True,
    )

    lrelease = _tool("pyside6-lrelease")
    print("==> Compiling")
    subprocess.run([lrelease, str(TS_FILE), "-qm", str(QM_FILE)], check=True)

    print(f"\nDone: {TS_FILE.relative_to(ROOT)} -> {QM_FILE.relative_to(ROOT)}")
    print(
        "Check for new or changed strings: "
        '`grep -c \'type="unfinished"\' assets/i18n/quickocr_en.ts`'
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
