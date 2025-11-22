"""Tests for OCR preprocessing."""
import pytest
from PIL import Image
import numpy as np
from app.services.ocr_service import OCRService

class TestPreprocessing:
    """Tests for image preprocessing."""
    
    def test_preprocess_converts_to_grayscale(self):
        """Test that image is converted to grayscale."""
        ocr_service = OCRService()
        # Create RGB image
        image = Image.new('RGB', (100, 100), color='red')
        
        processed = ocr_service._preprocess_image(image)
        
        assert processed.mode == 'L'
        
    def test_preprocess_resizes_small_images(self):
        """Test that small images are resized."""
        ocr_service = OCRService()
        # Create small image
        width, height = 500, 500
        image = Image.new('L', (width, height), color=255)
        
        processed = ocr_service._preprocess_image(image)
        
        # Should be 2x larger
        assert processed.width == width * 2
        assert processed.height == height * 2
        
    def test_preprocess_does_not_resize_large_images(self):
        """Test that large images are not resized."""
        ocr_service = OCRService()
        # Create large image
        width, height = 1200, 1200
        image = Image.new('L', (width, height), color=255)
        
        processed = ocr_service._preprocess_image(image)
        
        assert processed.width == width
        assert processed.height == height
        
    def test_preprocess_applies_thresholding(self):
        """Test that image is binarized."""
        ocr_service = OCRService()
        # Create grayscale image with gradient
        image = Image.new('L', (256, 1))
        for i in range(256):
            image.putpixel((i, 0), i)
            
        processed = ocr_service._preprocess_image(image)
        
        # Check values are only 0 or 255
        # Note: Median filter might affect boundary pixels, but mostly should be binary
        # Let's check a clear dark pixel and a clear light pixel
        
        # Pixel 50 (dark) should be 0
        # Pixel 200 (light) should be 255
        # Note: resizing might happen if width < 1000, so we need to account for that
        # 256 < 1000, so it will be resized to 512
        
        # Get data as list
        data = list(processed.getdata())
        unique_values = set(data)
        
        # Should mostly be 0 and 255
        # Median filter on a gradient might produce intermediate values at the boundary?
        # Actually, median filter on a binary step edge preserves the edge.
        # But resizing with LANCZOS introduces anti-aliasing (intermediate values).
        # Wait, thresholding is applied AFTER resizing in my implementation?
        # Let's check the order in implementation:
        # 1. Grayscale
        # 2. Resize (LANCZOS) -> introduces gray
        # 3. Threshold -> makes it binary
        # 4. MedianFilter -> operates on binary image, output should be binary-ish
        
        # So output should be strictly 0 or 255?
        # Median filter on 0/255 image returns 0/255.
        
        assert {0, 255}.issuperset(unique_values)
