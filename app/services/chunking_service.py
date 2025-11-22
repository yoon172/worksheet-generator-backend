"""Service for chunking documents into manageable pieces."""
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
import tiktoken
from app.config import settings
from app.schemas.document import DocumentChunk


class ChunkingService:
    """Service for splitting documents into semantic chunks."""
    
    def __init__(self):
        """Initialize the chunking service."""
        # Use tiktoken for accurate OpenAI token counting
        try:
            self.encoding = tiktoken.encoding_for_model(settings.openai_model)
        except KeyError:
            # Fallback to cl100k_base encoding (used by gpt-4 and gpt-3.5-turbo)
            print(f"Warning: Model '{settings.openai_model}' not recognized by tiktoken. Using cl100k_base encoding as fallback.")
            self.encoding = tiktoken.get_encoding("cl100k_base")
        
        # Create text splitter with token-aware chunking
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=self._token_length,
            separators=[
                "\n\n",  # Paragraph breaks (preferred)
                "\n",    # Line breaks
                ". ",    # Sentences
                ", ",    # Clauses
                " ",     # Words
                ""       # Characters (last resort)
            ],
            is_separator_regex=False
        )
    
    def _token_length(self, text: str) -> int:
        """Calculate token length using tiktoken.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Number of tokens
        """
        return len(self.encoding.encode(text))
    
    def chunk_document(
        self, 
        text: str, 
        document_id: str,
        filename: str
    ) -> List[DocumentChunk]:
        """Split document text into chunks with metadata.
        
        Args:
            text: Full document text to chunk
            document_id: Unique document identifier
            filename: Original filename
            
        Returns:
            List of DocumentChunk objects
            
        Raises:
            ValueError: If text is empty or exceeds max chunks
        """
        if not text or len(text.strip()) == 0:
            raise ValueError("Cannot chunk empty text")
        
        # Split text into chunks
        chunks = self.text_splitter.split_text(text)
        
        if len(chunks) > settings.max_chunks_per_document:
            raise ValueError(
                f"Document too large: {len(chunks)} chunks exceeds maximum of "
                f"{settings.max_chunks_per_document}"
            )
        
        # Create DocumentChunk objects with metadata
        document_chunks = []
        total_chunks = len(chunks)
        
        for idx, chunk_text in enumerate(chunks):
            # Determine document section (beginning, middle, end)
            section = self._determine_section(idx, total_chunks)
            
            chunk = DocumentChunk(
                chunk_id=f"{document_id}_chunk_{idx}",
                document_id=document_id,
                chunk_index=idx,
                text=chunk_text,
                metadata={
                    "filename": filename,
                    "total_chunks": total_chunks,
                    "section": section,
                    "token_count": self._token_length(chunk_text)
                }
            )
            document_chunks.append(chunk)
        
        return document_chunks
    
    def _determine_section(self, chunk_index: int, total_chunks: int) -> str:
        """Determine which section of the document a chunk belongs to.
        
        Args:
            chunk_index: Index of the chunk (0-based)
            total_chunks: Total number of chunks
            
        Returns:
            Section name: 'beginning', 'middle', or 'end'
        """
        if total_chunks <= 3:
            # For small documents, each chunk is its own section
            sections = ["beginning", "middle", "end"]
            return sections[min(chunk_index, 2)]
        
        # Divide into thirds
        third = total_chunks / 3
        if chunk_index < third:
            return "beginning"
        elif chunk_index < 2 * third:
            return "middle"
        else:
            return "end"
    
    def get_chunks_by_section(
        self, 
        chunks: List[DocumentChunk], 
        section: str
    ) -> List[DocumentChunk]:
        """Filter chunks by document section.
        
        Args:
            chunks: List of document chunks
            section: Section to filter by ('beginning', 'middle', 'end')
            
        Returns:
            Filtered list of chunks
        """
        return [
            chunk for chunk in chunks 
            if chunk.metadata.get("section") == section
        ]

