import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

import usagewidget

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("IBM Plex Mono", 8))
    widget = usagewidget.UsageWidget()
    widget.show()
    sys.exit(app.exec())