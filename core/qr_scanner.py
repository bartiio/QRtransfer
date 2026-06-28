import cv2
from pyzbar.pyzbar import decode
from pyzbar.wrapper import ZBarSymbol
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage
import mss
import numpy as np

class QRScannerThread(QThread):
    # Signals to communicate with the GUI
    data_detected = Signal(str)
    frame_ready = Signal(QImage)
    error_occurred = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = False
        self.source_type = "camera" # 'camera' or 'screen'
        self.camera_index = 0

    def set_source(self, source_type, camera_index=0):
        self.source_type = source_type
        self.camera_index = camera_index

    def run(self):
        self.running = True
        
        if self.source_type == "camera":
            self._run_camera()
        elif self.source_type == "screen":
            self._run_screen()

    def stop(self):
        self.running = False
        self.wait()

    def _run_camera(self):
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.error_occurred.emit("Cannot open camera.")
            return

        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue

            # Process frame for QR code
            self._process_frame(frame)

        cap.release()

    def _run_screen(self):
        with mss.mss() as sct:
            # Używamy całego głównego monitora (indeks 1) lub połączonych ekranów (indeks 0)
            monitor_idx = 1 if len(sct.monitors) > 1 else 0
            monitor = sct.monitors[monitor_idx]
            
            while self.running:
                # Capture the screen region
                sct_img = sct.grab(monitor)
                # Convert to numpy array (BGRA)
                img = np.array(sct_img)
                # Convert BGRA to BGR for OpenCV
                frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                # Process frame for QR code
                self._process_frame(frame)
                
                # Small delay to reduce CPU usage
                self.msleep(50)

    def _process_frame(self, frame):
        # Decode QR codes from the frame
        # We only look for QR codes to speed up processing
        decoded_objects = decode(frame, symbols=[ZBarSymbol.QRCODE])
        
        for obj in decoded_objects:
            try:
                # Assuming data is encoded as utf-8 strings
                data = obj.data.decode('utf-8')
                self.data_detected.emit(data)
                
                # Draw a rectangle around the detected QR code
                points = obj.polygon
                if len(points) == 4:
                    pts = np.array(points, np.int32)
                    pts = pts.reshape((-1, 1, 2))
                    cv2.polylines(frame, [pts], True, (0, 255, 0), 3)
            except Exception as e:
                print(f"Error decoding QR data: {e}")

        # Convert frame to QImage for GUI display
        # OpenCV uses BGR, QImage expects RGB
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        
        q_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.frame_ready.emit(q_img)
