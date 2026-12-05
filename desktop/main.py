from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from desktop.views.reference_dashboard import ReferenceMainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Ergeffix Environmental Data Analysis Console")
    app.setOrganizationName("Ergeffix")

    window = ReferenceMainWindow(PROJECT_ROOT)
    icon_path = PROJECT_ROOT / "desktop" / "assets" / "ergeffix-logo.png"
    app.setWindowIcon(QIcon(str(icon_path)))
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
