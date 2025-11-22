import sys
from pdf2image import convert_from_path
import pytesseract
import PyPDF2

file_path = "/app/test_doc.pdf"

print(f"Analyzing {file_path}...")

# 1. Check if text-based
try:
    reader = PyPDF2.PdfReader(file_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    
    print(f"PyPDF2 Extracted Text Length: {len(text)}")
    if len(text.strip()) > 50:
        print("Result: Text-based PDF (Compatible)")
        sys.exit(0)
    else:
        print("Result: Scanned PDF (Requires OCR)")
except Exception as e:
    print(f"PyPDF2 Error: {e}")

# 2. Check OCR
try:
    print("Attempting OCR on first page...")
    images = convert_from_path(file_path, first_page=1, last_page=1)
    if not images:
        print("Error: Could not convert PDF to image")
        sys.exit(1)
        
    image = images[0]
    print(f"Image size: {image.size}, Mode: {image.mode}")
    
    # Try standard
    text = pytesseract.image_to_string(image)
    print(f"OCR Raw Text Length: {len(text)}")
    
    # Try grayscale
    gray_image = image.convert('L')
    gray_text = pytesseract.image_to_string(gray_image)
    print(f"OCR Grayscale Text Length: {len(gray_text)}")
    
    if len(text.strip()) > 10 or len(gray_text.strip()) > 10:
        print("Result: OCR Successful (Compatible)")
        print("Sample Text:")
        print(gray_text[:200])
    else:
        print("Result: OCR Failed (Incompatible or Empty)")

except Exception as e:
    print(f"OCR Error: {e}")
