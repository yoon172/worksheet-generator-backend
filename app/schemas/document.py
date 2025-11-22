"""Document and chunk schemas for vector storage."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID, uuid4


class DocumentChunk(BaseModel):
    """Represents a chunk of a document."""
    
    chunk_id: str = Field(description="Unique identifier for the chunk")
    document_id: str = Field(description="Parent document identifier")
    chunk_index: int = Field(description="Position of chunk in document (0-based)")
    text: str = Field(description="Text content of the chunk")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (page, section, etc.)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "chunk_id": "doc123_chunk_0",
                "document_id": "doc123",
                "chunk_index": 0,
                "text": "The solar system consists of...",
                "metadata": {
                    "total_chunks": 10,
                    "section": "beginning"
                }
            }
        }


class DocumentMetadata(BaseModel):
    """Metadata about a processed document."""
    
    document_id: str = Field(description="Unique document identifier")
    filename: str = Field(description="Original filename")
    file_type: str = Field(description="File extension")
    total_chunks: int = Field(description="Number of chunks created")
    total_characters: int = Field(description="Total character count")
    collection_name: str = Field(description="Qdrant collection name")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc123",
                "filename": "biology_chapter.pdf",
                "file_type": ".pdf",
                "total_chunks": 10,
                "total_characters": 8500,
                "collection_name": "worksheet_doc_doc123"
            }
        }


class UploadResponse(BaseModel):
    """Response from document upload and processing."""
    
    document_id: str = Field(description="Unique document identifier")
    filename: str = Field(description="Original filename")
    total_chunks: int = Field(description="Number of chunks created")
    message: str = Field(description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc123",
                "filename": "biology_chapter.pdf",
                "total_chunks": 10,
                "message": "Document processed successfully"
            }
        }

