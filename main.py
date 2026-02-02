# main.py
import sys
from PySide6 import QtWidgets

from ui import SnippetVaultWindow


def main() -> None:
    app = QtWidgets.QApplication(sys.argv)

    window = SnippetVaultWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
