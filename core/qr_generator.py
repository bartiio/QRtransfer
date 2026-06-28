import qrcode
from PySide6.QtGui import QImage, QPixmap
import io
from PIL import Image

def generate_qr_pixmap(data: str, size=400):
    """
    Generates a QR code from the given data and returns a QPixmap of the given size.
    Data should be a string (e.g. JSON string).
    """
    qr = qrcode.QRCode(
        version=None, # auto
        error_correction=qrcode.constants.ERROR_CORRECT_L, # Low error correction for more capacity
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert PIL Image to QPixmap
    byte_array = io.BytesIO()
    img.get_image().save(byte_array, format='PNG')
    
    qimg = QImage.fromData(byte_array.getvalue())
    pixmap = QPixmap.fromImage(qimg)
    
    # Scale it to desired size
    pixmap = pixmap.scaled(size, size)
    
    return pixmap

def generate_qr_grid(data_list, grid_size=(2, 2), size=800):
    """
    Generates a grid of QR codes.
    data_list: list of strings (data for each QR code)
    grid_size: tuple (cols, rows)
    size: the final size of the combined QPixmap
    """
    cols, rows = grid_size
    cell_size = size // max(cols, rows)
    
    images = []
    for data in data_list:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").get_image()
        img = img.resize((cell_size, cell_size), Image.Resampling.NEAREST)
        images.append(img)
        
    grid_img = Image.new('RGB', (cols * cell_size, rows * cell_size), color='white')
    
    for i, img in enumerate(images):
        col = i % cols
        row = i // cols
        if row >= rows:
            break
        grid_img.paste(img, (col * cell_size, row * cell_size))
        
    byte_array = io.BytesIO()
    grid_img.save(byte_array, format='PNG')
    
    qimg = QImage.fromData(byte_array.getvalue())
    pixmap = QPixmap.fromImage(qimg)
    pixmap = pixmap.scaled(size, size)
    
    return pixmap
