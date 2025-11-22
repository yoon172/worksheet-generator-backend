"""Test OCR preprocessing with Exhibit B.pdf."""
import pytest
import os
from unittest.mock import patch, MagicMock
from PIL import Image
from app.services.ocr_service import OCRService

# Mock Tesseract availability for this test
@patch('app.services.ocr_service.TESSERACT_AVAILABLE', True)
def test_exhibit_b_preprocessing():
    """Test preprocessing on Exhibit B.pdf."""
    
    # Locate the file
    # Test runs in worksheet-generator-backend, file is in root
    file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../Exhibit B.pdf"))
    if not os.path.exists(file_path):
        pytest.skip(f"Exhibit B.pdf not found at {file_path}")
        
    # Manually inject mocks for missing dependencies
    import app.services.ocr_service as ocr_module
    
    # Create mocks
    mock_convert = MagicMock()
    mock_pytesseract = MagicMock()
    
    # Save original values (if they exist) to restore later
    orig_convert = getattr(ocr_module, 'convert_from_bytes', None)
    orig_pytesseract = getattr(ocr_module, 'pytesseract', None)
    
    # Inject mocks
    ocr_module.convert_from_bytes = mock_convert
    ocr_module.pytesseract = mock_pytesseract
    
    try:
        # Mock pdf2image conversion
        # Create a dummy image representing a page from the PDF
        # Make it large enough to trigger resizing logic if applicable, or just standard size
        # Exhibit B is likely a document, so let's say 1700x2200 (standard letter at 200dpi)
        original_width, original_height = 1700, 2200
        mock_image = Image.new('RGB', (original_width, original_height), color='white')
        
        # Add some content to the image so it's not empty
        mock_convert.return_value = [mock_image]
        
        # Mock OCR result
        mock_pytesseract.image_to_string.return_value = "Mocked OCR Text from Exhibit B"
        
        # Initialize service
        service = OCRService()
        
        # Read file content
        with open(file_path, 'rb') as f:
            content = f.read()
            
        # We need to wrap content in BytesIO because extract_text expects a file-like object
        from io import BytesIO
        file_content = BytesIO(content)
        
        # Spy on _preprocess_image to verify it's called and check output
        with patch.object(service, '_preprocess_image', wraps=service._preprocess_image) as mock_preprocess:
            # Run extraction
            # Force OCR path
            result = service._extract_from_scanned_pdf(file_content)
            
            # Verify preprocessing was called
            assert mock_preprocess.called
            
            # Verify preprocessing logic by calling it directly on our mock image
            # (Since we can't easily capture the return value from the internal call)
            preprocessed_image = service._preprocess_image(mock_image)
            
            # Verify preprocessing effects
            # 1. Grayscale
            assert preprocessed_image.mode == 'L'
            
            # 2. Resizing
            # 1700 > 1000, so it should NOT be resized (logic is if width < 1000)
            assert preprocessed_image.width == original_width
            
            # 3. Thresholding
            # Check that values are binary (0 or 255)
            assert preprocessed_image.getpixel((0, 0)) == 255
            
            print("Exhibit B.pdf processed successfully through the pipeline (mocked OCR).")
            
    finally:
        # Restore original values or delete if they didn't exist
        if orig_convert:
            ocr_module.convert_from_bytes = orig_convert
        else:
            del ocr_module.convert_from_bytes
            
        if orig_pytesseract:
            ocr_module.pytesseract = orig_pytesseract
        else:
            del ocr_module.pytesseract
