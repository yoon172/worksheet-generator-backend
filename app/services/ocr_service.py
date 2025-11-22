"""OCR Service for text extraction from documents and images."""
from io import BytesIO
from typing import BinaryIO, Optional
import os
import logging

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

try:
    import pytesseract
    from pdf2image import convert_from_bytes
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

from PIL import Image, ImageEnhance, ImageOps

logger = logging.getLogger(__name__)


class OCRService:
    """Service for extracting text from PDFs and images.
    
    Supports:
    - Text-based PDFs (PyPDF2) - fast, no OCR needed
    - Scanned PDFs (Tesseract) - slower, requires OCR
    - Images (Tesseract) - OCR processing
    """
    
    SUPPORTED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg'}
    SUPPORTED_PDF_EXTENSIONS = {'.pdf'}
    
    def __init__(self):
        """Initialize OCR service."""
        if not PYPDF2_AVAILABLE:
            logger.warning("PyPDF2 not installed. PDF text extraction will fail.")
        if not TESSERACT_AVAILABLE:
            logger.warning("Tesseract not installed. OCR for scanned PDFs/images will fail.")
    
    def extract_text(self, file_content: BinaryIO, filename: str) -> str:
        """Extract text from uploaded file.
        
        Args:
            file_content: Binary file content
            filename: Original filename
            
        Returns:
            Extracted text
            
        Raises:
            ValueError: If file type is not supported
        """
        file_ext = os.path.splitext(filename)[1].lower()
        
        if file_ext not in (self.SUPPORTED_IMAGE_EXTENSIONS | self.SUPPORTED_PDF_EXTENSIONS):
            raise ValueError(f"Unsupported file type: {file_ext}")
        
        if self._is_pdf(filename):
            return self._extract_from_pdf(file_content)
        elif self._is_image(filename):
            return self._extract_from_image(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")
    
    def _is_pdf(self, filename: str) -> bool:
        """Check if file is a PDF.
        
        Args:
            filename: File name to check
            
        Returns:
            True if PDF, False otherwise
        """
        return os.path.splitext(filename)[1].lower() in self.SUPPORTED_PDF_EXTENSIONS
    
    def _is_image(self, filename: str) -> bool:
        """Check if file is an image.
        
        Args:
            filename: File name to check
            
        Returns:
            True if image, False otherwise
        """
        return os.path.splitext(filename)[1].lower() in self.SUPPORTED_IMAGE_EXTENSIONS
    
    
    def _extract_from_pdf(self, file_content: BinaryIO) -> str:
        """Extract text from PDF file.
        
        Uses a hybrid approach:
        1. Try text extraction on all pages first
        2. Calculate % of pages with meaningful text
        3. If most pages have text, use that (skip OCR)
        4. If most pages lack text, use OCR on entire document
        
        Args:
            file_content: PDF file content
            
        Returns:
            Extracted text
        """
        if not PYPDF2_AVAILABLE:
            raise ImportError("PyPDF2 is not installed. Cannot process PDF files.")
        
        try:
            # Try text extraction first (for text-based PDFs)
            pdf_reader = PyPDF2.PdfReader(file_content)
            total_pages = len(pdf_reader.pages)
            
            logger.info(f"PDF has {total_pages} pages, attempting text extraction")
            
            # Extract text from all pages and track success
            text_parts = []
            pages_with_text = 0
            MIN_CHARS_PER_PAGE = 50  # Minimum characters to consider a page as having text
            
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                text_parts.append(page_text if page_text else "")
                
                # Count pages with meaningful text
                if page_text and len(page_text.strip()) >= MIN_CHARS_PER_PAGE:
                    pages_with_text += 1
            
            # Calculate success rate
            success_rate = pages_with_text / total_pages if total_pages > 0 else 0
            full_text = "\n\n".join(text_parts)
            
            logger.info(f"Text extraction: {pages_with_text}/{total_pages} pages have text ({success_rate:.1%} success rate)")
            
            # Decision logic: If >= 70% of pages have embedded text, use that
            # Otherwise, fall back to OCR
            if success_rate >= 0.7:
                logger.info(f"Using text extraction (success rate {success_rate:.1%})")
                logger.info(f"Extracted {len(full_text)} characters from PDF")
                return full_text
            else:
                logger.info(f"Low text extraction rate ({success_rate:.1%}), using OCR")
                return self._extract_from_scanned_pdf(file_content)
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            # Fall back to OCR
            return self._extract_from_scanned_pdf(file_content)

    
    def _extract_from_scanned_pdf(self, file_content: BinaryIO) -> str:
        """Extract text from scanned PDF using OCR.
        
        Args:
            file_content: PDF file content
            
        Returns:
            OCR-extracted text
        """
        if not TESSERACT_AVAILABLE:
            raise ImportError("Tesseract is not installed. Cannot process scanned PDF.")
        
        try:
            # Convert PDF to images
            file_content.seek(0)
            images = convert_from_bytes(file_content.read(), dpi=300)
            
            # OCR each page
            text_parts = []
            print(f"DEBUG: Converted PDF to {len(images)} images")
            for i, image in enumerate(images):
                print(f"DEBUG: Processing page {i+1}")
                print(f"DEBUG: Image size: {image.size}, Mode: {image.mode}")
                
                # Preprocess image
                processed_image = self._preprocess_image(image)
                
                page_text = pytesseract.image_to_string(processed_image)
                print(f"DEBUG: Page {i+1} text length: {len(page_text)}")
                if page_text.strip():
                    text_parts.append(page_text)
            
            full_text = "\n\n".join(text_parts)
            print(f"DEBUG: Total extracted text length: {len(full_text)}")
            logger.info(f"OCR extracted {len(full_text)} characters from {len(images)} pages")
            return full_text
            
        except Exception as e:
            logger.error(f"Error during OCR: {e}")
            raise RuntimeError(f"Failed to perform OCR on document: {str(e)}")
    

    
    def _extract_from_image(self, file_content: BinaryIO) -> str:
        """Extract text from image file using OCR.
        
        Args:
            file_content: Image file content
            
        Returns:
            Extracted text
        """
        if not TESSERACT_AVAILABLE:
            raise ImportError("Tesseract is not installed. Cannot process image.")
        
        try:
            # Load image
            image = Image.open(file_content)
            
            # Preprocess image
            processed_image = self._preprocess_image(image)
            
            # Perform OCR
            text = pytesseract.image_to_string(processed_image)
            
            if len(text.strip()) < 10:
                logger.warning("Very little text extracted from image")
                raise ValueError("Could not extract meaningful text from image. Please try a clearer image.")
            
            logger.info(f"OCR extracted {len(text)} characters from image")
            return text
            
        except Exception as e:
            logger.error(f"Error during image OCR: {e}")
            raise RuntimeError(f"Failed to perform OCR on image: {str(e)}")

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results.
        
        Steps:
        1. Convert to grayscale
        2. Resize if too small
        3. Apply thresholding (binarization)
        4. Denoise
        
        Args:
            image: Input PIL Image
            
        Returns:
            Preprocessed PIL Image
        """
        # 1. Convert to grayscale
        if image.mode != 'L':
            image = image.convert('L')
        
        # 2. Resize if too small (width < 1000px)
        if image.width < 1000:
            new_width = image.width * 2
            new_height = image.height * 2
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
        # 3. Apply thresholding (binarization)
        # Simple binary thresholding
        threshold = 128
        image = image.point(lambda p: 255 if p > threshold else 0)
        
        # 4. Denoise
        # Median filter is good for salt-and-pepper noise
        from PIL import ImageFilter
        image = image.filter(ImageFilter.MedianFilter(3))
        
        return image
    


