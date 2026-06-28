import json
import base64
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLabel, QFileDialog, QMessageBox, QComboBox, QProgressBar, QFileIconProvider)
from PySide6.QtCore import Qt, QFileInfo
from PySide6.QtGui import QPixmap

from core.file_handler import FileHandler
from core.qr_generator import generate_qr_pixmap, generate_qr_grid
from core.qr_scanner import QRScannerThread

class UploadView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_handler = None
        self.current_chunk_index = 0
        self.transfer_state = "IDLE" # IDLE, WAITING_ACK_INIT, SENDING_DATA
        
        self.setup_ui()
        
        self.scanner = QRScannerThread()
        self.scanner.data_detected.connect(self.handle_qr_data)
        self.scanner.frame_ready.connect(self.update_camera_feed)
        
        # Debounce to prevent multiple reads of the same QR in a row
        self.last_scanned_data = None
        
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        
        # Top controls
        controls_layout = QHBoxLayout()
        self.btn_select_file = QPushButton("Select File to Upload")
        self.btn_select_file.clicked.connect(self.select_file)
        
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Scan with Camera", "Scan Screen"])
        
        self.btn_start = QPushButton("Start Sharing")
        self.btn_start.clicked.connect(self.start_sharing)
        self.btn_start.setEnabled(False)
        
        controls_layout.addWidget(self.btn_select_file)
        controls_layout.addWidget(self.source_combo)
        controls_layout.addWidget(self.btn_start)
        main_layout.addLayout(controls_layout)
        
        # File Info & Status
        info_layout = QHBoxLayout()
        self.lbl_file_icon = QLabel()
        self.lbl_file_icon.setFixedSize(32, 32)
        self.lbl_file_icon.hide()
        
        self.lbl_status = QLabel("Select a file to begin.")
        self.lbl_status.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_status.setStyleSheet("font-size: 16px;")
        
        info_layout.addWidget(self.lbl_file_icon)
        info_layout.addWidget(self.lbl_status)
        info_layout.addStretch()
        main_layout.addLayout(info_layout)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        main_layout.addWidget(self.progress_bar)
        
        # Split view for QR display and Scanner view
        split_layout = QHBoxLayout()
        split_layout.setSpacing(20)
        
        # Left: Generate QR
        qr_card = QWidget()
        qr_card.setObjectName("Card")
        qr_card.setProperty("class", "Card")
        qr_layout = QVBoxLayout(qr_card)
        
        qr_title = QLabel("Your QR Code (Show to receiver)")
        qr_title.setAlignment(Qt.AlignCenter)
        qr_title.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        qr_layout.addWidget(qr_title)
        
        self.lbl_qr_display = QLabel()
        self.lbl_qr_display.setMinimumSize(400, 400)
        self.lbl_qr_display.setAlignment(Qt.AlignCenter)
        qr_layout.addWidget(self.lbl_qr_display)
        split_layout.addWidget(qr_card)
        
        # Right: Scanner
        scanner_card = QWidget()
        scanner_card.setObjectName("Card")
        scanner_card.setProperty("class", "Card")
        scanner_layout = QVBoxLayout(scanner_card)
        
        scanner_title = QLabel("Scanner (Looking for ACKs)")
        scanner_title.setAlignment(Qt.AlignCenter)
        scanner_title.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        scanner_layout.addWidget(scanner_title)
        
        self.lbl_scanner_display = QLabel()
        self.lbl_scanner_display.setMinimumSize(400, 400)
        self.lbl_scanner_display.setAlignment(Qt.AlignCenter)
        scanner_layout.addWidget(self.lbl_scanner_display)
        split_layout.addWidget(scanner_card)
        
        main_layout.addLayout(split_layout)
        
    def select_file(self):
        filters = "All files (*);;Documents (*.pdf *.doc *.docx *.txt);;Images (*.png *.jpg *.jpeg *.gif);;Archives (*.zip *.rar *.7z);;Video (*.mp4 *.mkv *.avi)"
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File", "", filters)
        if file_path:
            self.file_handler = FileHandler(file_path)
            meta = self.file_handler.get_metadata()
            
            # Show icon
            provider = QFileIconProvider()
            icon = provider.icon(QFileInfo(file_path))
            self.lbl_file_icon.setPixmap(icon.pixmap(32, 32))
            self.lbl_file_icon.show()
            
            self.lbl_status.setText(f"Selected: {meta['name']} ({meta['size']} bytes, {meta['chunks']} chunks)")
            self.btn_start.setEnabled(True)
            self.progress_bar.hide()
            self.progress_bar.setValue(0)

    def start_sharing(self):
        if not self.file_handler:
            return
            
        self.btn_select_file.setEnabled(False)
        self.btn_start.setEnabled(False)
        self.source_combo.setEnabled(False)
        
        source = "camera" if self.source_combo.currentIndex() == 0 else "screen"
        self.scanner.set_source(source)
        self.scanner.start()
        
        self.transfer_state = "WAITING_ACK_INIT"
        self.current_chunk_index = 0
        self.last_scanned_data = None
        
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Waiting for receiver...")
        
        # Show INIT QR
        meta = self.file_handler.get_metadata()
        init_data = {
            "type": "INIT",
            "name": meta["name"],
            "size": meta["size"],
            "chunks": meta["chunks"],
            "hash": meta["hash"]
        }
        self.show_qr(json.dumps(init_data))
        self.lbl_status.setText("Waiting for connection from receiver...")

    def show_qr(self, data_str):
        pixmap = generate_qr_pixmap(data_str, size=400)
        self.lbl_qr_display.setPixmap(pixmap)

    def update_camera_feed(self, q_img):
        pixmap = QPixmap.fromImage(q_img).scaled(
            self.lbl_scanner_display.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.lbl_scanner_display.setPixmap(pixmap)

    def handle_qr_data(self, data):
        if data == self.last_scanned_data:
            return
            
        try:
            packet = json.loads(data)
        except json.JSONDecodeError:
            return
            
        ptype = packet.get("type")
        
        if self.transfer_state == "WAITING_ACK_INIT" and ptype == "ACK_INIT":
            self.last_scanned_data = data
            self.transfer_state = "SENDING_DATA"
            self.lbl_status.setText("Sending data...")
            self.send_chunk(0)
            
        elif self.transfer_state == "SENDING_DATA" and ptype == "ACK_DATA":
            ack_idx = packet.get("index")
            if ack_idx >= self.current_chunk_index:
                self.last_scanned_data = data
                self.current_chunk_index = ack_idx + 1
                
                # Update progress
                progress = int((self.current_chunk_index / self.file_handler.total_chunks) * 100)
                self.progress_bar.setValue(progress)
                self.progress_bar.setFormat(f"Sending... {progress}%")
                
                if self.current_chunk_index < self.file_handler.total_chunks:
                    self.send_chunk(self.current_chunk_index)
                else:
                    self.transfer_complete()

    def send_chunk(self, index):
        chunks_to_send = []
        for i in range(index, min(index + 4, self.file_handler.total_chunks)):
            chunk_data = self.file_handler.get_chunk(i)
            b64_data = base64.b64encode(chunk_data).decode('utf-8')
            packet = {
                "type": "DATA",
                "index": i,
                "data": b64_data
            }
            chunks_to_send.append(json.dumps(packet))
            
        if len(chunks_to_send) > 1:
            pixmap = generate_qr_grid(chunks_to_send, grid_size=(2, 2), size=600)
            self.lbl_qr_display.setPixmap(pixmap)
        elif len(chunks_to_send) == 1:
            self.show_qr(chunks_to_send[0])

    def transfer_complete(self):
        self.transfer_state = "IDLE"
        self.scanner.stop()
        self.lbl_status.setText("Transfer completed successfully!")
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("Completed 100%")
        self.lbl_qr_display.clear()
        self.lbl_scanner_display.clear()
        
        QMessageBox.information(self, "Success", "The file was sent entirely.")
        
        self.btn_select_file.setEnabled(True)
        self.source_combo.setEnabled(True)
        self.btn_start.setEnabled(False)
        self.file_handler = None
        self.lbl_file_icon.hide()
        
    def stop(self):
        if self.scanner.isRunning():
            self.scanner.stop()
