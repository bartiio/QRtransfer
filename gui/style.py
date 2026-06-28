DARK_THEME_QSS = """
/* Globalne tło i czcionka */
QWidget {
    background-color: #121212;
    color: #e0e0e0;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 14px;
}

/* Karty (np. dla QR kodu i skanera) */
.Card {
    background-color: #1e1e1e;
    border-radius: 12px;
    border: 1px solid #333333;
}

/* Nagłówki i tytuły */
QLabel#Title {
    font-size: 32px;
    font-weight: bold;
    color: #ffffff;
}
QLabel#Subtitle {
    font-size: 16px;
    color: #aaaaaa;
}

/* Przyciski */
QPushButton {
    background-color: #0078d7; /* Akcent */
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #005a9e;
}
QPushButton:pressed {
    background-color: #004275;
}
QPushButton:disabled {
    background-color: #333333;
    color: #777777;
}

/* Przyciski w menu (większe) */
QPushButton#MenuButton {
    font-size: 16px;
    padding: 15px 30px;
    border-radius: 12px;
    background-color: #1e1e1e;
    border: 1px solid #333333;
    color: #e0e0e0;
}
QPushButton#MenuButton:hover {
    background-color: #2a2a2a;
    border: 1px solid #0078d7;
}
QPushButton#MenuButton:pressed {
    background-color: #0078d7;
    color: white;
}

/* ComboBox */
QComboBox {
    background-color: #1e1e1e;
    border: 1px solid #333333;
    border-radius: 6px;
    padding: 5px 10px;
    color: white;
}
QComboBox::drop-down {
    border: none;
}
QComboBox:hover {
    border: 1px solid #0078d7;
}

/* Pasek Postępu */
QProgressBar {
    background-color: #1e1e1e;
    border: 1px solid #333333;
    border-radius: 8px;
    text-align: center;
    color: white;
    font-weight: bold;
}
QProgressBar::chunk {
    background-color: #0078d7;
    border-radius: 7px;
}
"""
