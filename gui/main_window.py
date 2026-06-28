from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton, QStackedWidget, QLabel, QGraphicsOpacityEffect
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPixmap
from gui.upload_view import UploadView
from gui.download_view import DownloadView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QRTRNSFR")
        self.resize(900, 700)
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(20)
        
        self.stacked_widget = QStackedWidget()
        
        # Opacity effect for animation
        self.opacity_effect = QGraphicsOpacityEffect(self.stacked_widget)
        self.stacked_widget.setGraphicsEffect(self.opacity_effect)
        
        self.anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim.setDuration(250)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)
        
        self.layout.addWidget(self.stacked_widget)
        
        self.setup_menu_view()
        
        self.upload_view = UploadView()
        self.download_view = DownloadView()
        
        self.stacked_widget.addWidget(self.menu_view)
        self.stacked_widget.addWidget(self.upload_view)
        self.stacked_widget.addWidget(self.download_view)
        
        # Navigation bar
        self.nav_layout = QVBoxLayout()
        self.btn_back = QPushButton("← Back to Menu")
        self.btn_back.clicked.connect(self.show_menu)
        self.btn_back.hide()
        self.nav_layout.addWidget(self.btn_back, 0, Qt.AlignLeft)
        self.layout.addLayout(self.nav_layout)
        
        self.pending_widget = None
        self.anim.finished.connect(self._on_fade_out_finished)
        
    def setup_menu_view(self):
        self.menu_view = QWidget()
        layout = QVBoxLayout(self.menu_view)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(15)
        
        # Logo SVG
        logo_label = QLabel()
        logo_pixmap = QPixmap("assets/logo.svg")
        if not logo_pixmap.isNull():
            logo_label.setPixmap(logo_pixmap.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo_label)
        
        title = QLabel("by Szal0m")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        subtitle = QLabel("File exchange via QR codes")
        subtitle.setObjectName("Subtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)
        
        layout.addSpacing(50)
        
        self.btn_goto_upload = QPushButton("Upload File")
        self.btn_goto_upload.setObjectName("MenuButton")
        self.btn_goto_upload.clicked.connect(self.show_upload)
        layout.addWidget(self.btn_goto_upload, 0, Qt.AlignCenter)
        
        self.btn_goto_download = QPushButton("Download File")
        self.btn_goto_download.setObjectName("MenuButton")
        self.btn_goto_download.clicked.connect(self.show_download)
        layout.addWidget(self.btn_goto_download, 0, Qt.AlignCenter)

    def _switch_with_animation(self, target_widget):
        if self.stacked_widget.currentWidget() == target_widget:
            return
        self.pending_widget = target_widget
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.start()

    def _on_fade_out_finished(self):
        if self.pending_widget:
            self.stacked_widget.setCurrentWidget(self.pending_widget)
            self.pending_widget = None
            self.anim.setStartValue(0.0)
            self.anim.setEndValue(1.0)
            self.anim.start()

    def show_menu(self):
        self.upload_view.stop()
        self.download_view.stop()
        self._switch_with_animation(self.menu_view)
        self.btn_back.hide()
        
    def show_upload(self):
        self._switch_with_animation(self.upload_view)
        self.btn_back.show()
        
    def show_download(self):
        self._switch_with_animation(self.download_view)
        self.btn_back.show()

    def closeEvent(self, event):
        self.upload_view.stop()
        self.download_view.stop()
        super().closeEvent(event)
