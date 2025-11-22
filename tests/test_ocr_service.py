"""Tests for OCR service."""
import pytest
from io import BytesIO
from PIL import Image


class TestOCRService:
    """Tests for OCR service functionality."""
    
    def test_ocr_service_can_be_imported(self):
        """Test that OCR service can be imported."""
        from app.services.ocr_service import OCRService
        assert OCRService is not None
    
    def test_ocr_service_extract_from_pdf(self, sample_pdf_file):
        """Test extracting text from PDF."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        filename, file_content, content_type = sample_pdf_file
        file_content.seek(0)
        
        text = ocr_service.extract_text(file_content, filename)
        assert isinstance(text, str)
        assert len(text) > 0
    
    def test_ocr_service_extract_from_image(self, sample_image_file):
        """Test extracting text from image."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        filename, file_content, content_type = sample_image_file
        file_content.seek(0)
        
        text = ocr_service.extract_text(file_content, filename)
        assert isinstance(text, str)
        # Mock implementation should return text
        assert len(text) > 0
    
    def test_ocr_service_validates_file_extension(self):
        """Test that OCR service validates file extensions."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        content = BytesIO(b"test content")
        
        with pytest.raises(ValueError, match="Unsupported file type"):
            ocr_service.extract_text(content, "test.exe")
    
    def test_ocr_service_handles_pdf_extension(self):
        """Test that PDF extension is recognized."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        assert ocr_service._is_pdf("document.pdf") is True
        assert ocr_service._is_pdf("document.PDF") is True
        assert ocr_service._is_pdf("document.txt") is False
    
    def test_ocr_service_handles_image_extensions(self):
        """Test that image extensions are recognized."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        assert ocr_service._is_image("photo.png") is True
        assert ocr_service._is_image("photo.jpg") is True
        assert ocr_service._is_image("photo.jpeg") is True
        assert ocr_service._is_image("photo.JPG") is True
        assert ocr_service._is_image("document.pdf") is False
    
    def test_ocr_service_extract_text_not_empty_for_valid_files(self):
        """Test that extracted text is not empty for valid files."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        
        # Test with PDF
        pdf_content = BytesIO(b"%PDF-1.4\nTest content")
        text = ocr_service.extract_text(pdf_content, "test.pdf")
        assert len(text) > 10  # Should have meaningful content
    
    def test_ocr_service_mock_returns_educational_content(self):
        """Test that mock OCR returns educational content."""
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        pdf_content = BytesIO(b"%PDF-1.4\nContent")
        text = ocr_service.extract_text(pdf_content, "textbook.pdf")
        
        # Mock should return content suitable for question generation
        assert len(text) > 50
        assert any(word in text.lower() for word in ['the', 'is', 'are', 'and'])

