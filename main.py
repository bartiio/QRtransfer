import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow
from gui.style import DARK_THEME_QSS

def main():
    app = QApplication(sys.argv)
    
    # Set style
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_THEME_QSS)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
