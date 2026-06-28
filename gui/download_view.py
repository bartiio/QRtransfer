import json
import base64
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLabel, QMessageBox, QComboBox, QFileDialog, QProgressBar, QFileIconProvider)
from PySide6.QtCore import Qt, QFileInfo
from PySide6.QtGui import QPixmap

from core.file_handler import FileAssembler
from core.qr_generator import generate_qr_pixmap
from core.qr_scanner import QRScannerThread

class DownloadView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.assembler = None
        self.transfer_state = "WAITING_INIT" # WAITING_INIT, RECEIVING_DATA
        self.last_scanned_data = None
        
        self.setup_ui()
        
        self.scanner = QRScannerThread()
        self.scanner.data_detected.connect(self.handle_qr_data)
        self.scanner.frame_ready.connect(self.update_camera_feed)
        
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        
        # Top controls
        controls_layout = QHBoxLayout()
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Scan with Camera", "Scan Screen"])
        
        self.btn_start = QPushButton("Start Listening")
        self.btn_start.clicked.connect(self.start_listening)
        
        controls_layout.addWidget(self.source_combo)
        controls_layout.addWidget(self.btn_start)
        main_layout.addLayout(controls_layout)
        
        # File Info & Status
        info_layout = QHBoxLayout()
        self.lbl_file_icon = QLabel()
        self.lbl_file_icon.setFixedSize(32, 32)
        self.lbl_file_icon.hide()
        
        self.lbl_status = QLabel("Click 'Start Listening' to wait for sender.")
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
        
        # Split view for Scanner view and QR display
        split_layout = QHBoxLayout()
        split_layout.setSpacing(20)
        
        # Left: Scanner
        scanner_card = QWidget()
        scanner_card.setObjectName("Card")
        scanner_card.setProperty("class", "Card")
        scanner_layout = QVBoxLayout(scanner_card)
        
        scanner_title = QLabel("Scanner (Looking for data)")
        scanner_title.setAlignment(Qt.AlignCenter)
        scanner_title.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        scanner_layout.addWidget(scanner_title)
        
        self.lbl_scanner_display = QLabel()
        self.lbl_scanner_display.setMinimumSize(400, 400)
        self.lbl_scanner_display.setAlignment(Qt.AlignCenter)
        scanner_layout.addWidget(self.lbl_scanner_display)
        split_layout.addWidget(scanner_card)
        
        # Right: Generate QR (ACKs)
        qr_card = QWidget()
        qr_card.setObjectName("Card")
        qr_card.setProperty("class", "Card")
        qr_layout = QVBoxLayout(qr_card)
        
        qr_title = QLabel("Your QR Code (ACKs)")
        qr_title.setAlignment(Qt.AlignCenter)
        qr_title.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        qr_layout.addWidget(qr_title)
        
        self.lbl_qr_display = QLabel()
        self.lbl_qr_display.setMinimumSize(400, 400)
        self.lbl_qr_display.setAlignment(Qt.AlignCenter)
        qr_layout.addWidget(self.lbl_qr_display)
        split_layout.addWidget(qr_card)
        
        main_layout.addLayout(split_layout)

    def start_listening(self):
        self.btn_start.setEnabled(False)
        self.source_combo.setEnabled(False)
        
        source = "camera" if self.source_combo.currentIndex() == 0 else "screen"
        self.scanner.set_source(source)
        self.scanner.start()
        
        self.transfer_state = "WAITING_INIT"
        self.last_scanned_data = None
        self.lbl_status.setText("Scanning for file data (INIT)...")
        self.lbl_qr_display.clear()
        self.lbl_file_icon.hide()
        
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Listening...")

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
        
        if self.transfer_state == "WAITING_INIT" and ptype == "INIT":
            self.last_scanned_data = data
            
            # Use icon provider to show file icon
            provider = QFileIconProvider()
            dummy_file = QFileInfo(packet['name'])
            icon = provider.icon(dummy_file)
            self.lbl_file_icon.setPixmap(icon.pixmap(32, 32))
            self.lbl_file_icon.show()
            
            # Styled MsgBox
            msgBox = QMessageBox(self)
            msgBox.setWindowTitle("Receiving File")
            msgBox.setText(f"Do you want to download '{packet['name']}' ({packet['size']} bytes, {packet['chunks']} chunks)?")
            msgBox.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            
            reply = msgBox.exec()
                                         
            if reply == QMessageBox.Yes:
                output_dir = QFileDialog.getExistingDirectory(self, "Select folder to save")
                if output_dir:
                    self.assembler = FileAssembler(packet, output_dir)
                    self.transfer_state = "RECEIVING_DATA"
                    self.lbl_status.setText(f"Downloading: {packet['name']}")
                    self.send_ack_init()
                else:
                    self.lbl_status.setText("Folder selection cancelled.")
                    self.reset()
            else:
                self.lbl_status.setText("Download rejected.")
                self.reset()

        elif self.transfer_state == "RECEIVING_DATA" and ptype == "DATA":
            idx = packet.get("index")
            # Make sure we don't process the same chunk again if sender is slow
            if idx not in self.assembler.chunks:
                self.last_scanned_data = data
                b64_data = packet.get("data")
                chunk_data = base64.b64decode(b64_data)
                
                self.assembler.add_chunk(idx, chunk_data)
                
                # Update progress
                progress = int((len(self.assembler.chunks) / self.assembler.total_chunks) * 100)
                self.progress_bar.setValue(progress)
                self.progress_bar.setFormat(f"Downloading... {progress}%")
                
                max_contiguous = -1
                for i in range(self.assembler.total_chunks):
                    if i in self.assembler.chunks:
                        max_contiguous = i
                    else:
                        break
                        
                self.send_ack_data(max_contiguous)
                
                if self.assembler.is_complete():
                    self.transfer_complete()

    def send_ack_init(self):
        packet = {"type": "ACK_INIT"}
        self.show_qr(json.dumps(packet))

    def send_ack_data(self, index):
        packet = {"type": "ACK_DATA", "index": index}
        self.show_qr(json.dumps(packet))

    def show_qr(self, data_str):
        pixmap = generate_qr_pixmap(data_str, size=400)
        self.lbl_qr_display.setPixmap(pixmap)

    def transfer_complete(self):
        self.transfer_state = "IDLE"
        self.scanner.stop()
        self.lbl_status.setText("Download finished. Verifying...")
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("Finished 100%")
        
        success, msg_or_path = self.assembler.save_and_verify()
        if success:
            QMessageBox.information(self, "Success", f"File saved successfully:\n{msg_or_path}")
            self.lbl_status.setText("Done!")
        else:
            QMessageBox.critical(self, "Verification Error", f"Error: {msg_or_path}")
            self.lbl_status.setText("Save/Verification error.")
            
        self.reset()

    def reset(self):
        if self.scanner.isRunning():
            self.scanner.stop()
        self.btn_start.setEnabled(True)
        self.source_combo.setEnabled(True)
        self.assembler = None
        self.transfer_state = "WAITING_INIT"
        self.lbl_qr_display.clear()

    def stop(self):
        if self.scanner.isRunning():
            self.scanner.stop()
