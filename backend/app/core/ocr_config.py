import os
import pytesseract
from pathlib import Path

# Tesseract OCR executable configuration
TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

def configure_tesseract():
    if not TESSERACT_PATH.exists():
        raise FileNotFoundError(
            f"Tesseract OCR not found: {TESSERACT_PATH}"
        )

    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)

    return True
