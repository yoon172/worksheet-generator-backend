"""Dependency injection providers."""
from functools import lru_cache
from app.services.ocr_service import OCRService
from app.services.worksheet_generator import WorksheetGenerator
from app.services.chunking_service import ChunkingService
from app.services.vector_service import VectorService
from app.config import settings


@lru_cache()
def get_ocr_service() -> OCRService:
    """Provide OCR service instance.
    
    Returns:
        OCRService instance
    """
    return OCRService()


@lru_cache()
def get_chunking_service() -> ChunkingService:
    """Provide chunking service instance.
    
    Returns:
        ChunkingService instance
    """
    return ChunkingService()


@lru_cache()
def get_vector_service() -> VectorService:
    """Provide vector service instance.
    
    Returns:
        VectorService instance
    """
    return VectorService()


@lru_cache()
def get_worksheet_generator() -> WorksheetGenerator:
    """Provide worksheet generator instance.
    
    Returns:
        WorksheetGenerator instance
    """
    return WorksheetGenerator(
        api_key=settings.openai_api_key,
        model=settings.openai_model
    )

