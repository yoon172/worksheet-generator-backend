"""Service for vector database operations with Qdrant."""
from typing import List, Optional, Dict, Any
from uuid import uuid4
import logging

from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue
)
from langchain_openai import OpenAIEmbeddings

from app.config import settings
from app.schemas.document import DocumentChunk, DocumentMetadata


logger = logging.getLogger(__name__)


class VectorService:
    """Service for managing document vectors in Qdrant."""
    
    def __init__(self):
        """Initialize Qdrant client and embeddings."""
        # Connect to Qdrant
        self.client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            timeout=60
        )
        
        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            openai_api_key=settings.openai_api_key
        )
        
        # Cache for embedding dimension (text-embedding-3-small = 1536)
        self._embedding_dimension: Optional[int] = None
    
    async def _get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding model.
        
        Returns:
            Embedding dimension
        """
        if self._embedding_dimension is None:
            # Get dimension by embedding a test string
            test_embedding = await self.embeddings.aembed_query("test")
            self._embedding_dimension = len(test_embedding)
        return self._embedding_dimension
    
    async def create_collection(self, document_id: str) -> str:
        """Create a new collection for a document.
        
        Args:
            document_id: Unique document identifier
            
        Returns:
            Collection name
        """
        collection_name = f"{settings.qdrant_collection_prefix}_{document_id}"
        
        # Get embedding dimension
        dimension = await self._get_embedding_dimension()
        
        # Create collection if it doesn't exist
        collections = self.client.get_collections().collections
        if collection_name not in [c.name for c in collections]:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE
                )
            )
            logger.info(f"Created collection: {collection_name}")
        
        return collection_name
    
    async def store_chunks(
        self, 
        chunks: List[DocumentChunk],
        collection_name: str
    ) -> None:
        """Store document chunks with embeddings in Qdrant.
        
        Args:
            chunks: List of document chunks to store
            collection_name: Qdrant collection name
        """
        if not chunks:
            raise ValueError("No chunks to store")
        
        # Extract texts for batch embedding
        texts = [chunk.text for chunk in chunks]
        
        # Generate embeddings in batch (more efficient)
        embeddings = await self.embeddings.aembed_documents(texts)
        
        # Create points for Qdrant
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            point = PointStruct(
                id=str(uuid4()),
                vector=embedding,
                payload={
                    "chunk_id": chunk.chunk_id,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                    "metadata": chunk.metadata
                }
            )
            points.append(point)
        
        # Upload to Qdrant
        self.client.upsert(
            collection_name=collection_name,
            points=points
        )
        
        logger.info(
            f"Stored {len(points)} chunks in collection {collection_name}"
        )
    
    async def search_chunks(
        self,
        collection_name: str,
        query: str,
        limit: int = 5,
        section_filter: Optional[str] = None
    ) -> List[DocumentChunk]:
        """Search for relevant chunks using semantic search.
        
        Args:
            collection_name: Qdrant collection name
            query: Search query text
            limit: Maximum number of results
            section_filter: Optional filter by section (beginning/middle/end)
            
        Returns:
            List of relevant DocumentChunk objects
        """
        # Generate query embedding
        query_embedding = await self.embeddings.aembed_query(query)
        
        # Build filter if section specified
        query_filter = None
        if section_filter:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="metadata.section",
                        match=MatchValue(value=section_filter)
                    )
                ]
            )
        
        # Search in Qdrant
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=limit,
            query_filter=query_filter
        )
        
        # Convert results to DocumentChunk objects
        chunks = []
        for result in results:
            payload = result.payload
            chunk = DocumentChunk(
                chunk_id=payload["chunk_id"],
                document_id=payload["document_id"],
                chunk_index=payload["chunk_index"],
                text=payload["text"],
                metadata=payload["metadata"]
            )
            chunks.append(chunk)
        
        return chunks
    
    async def get_chunks_by_section(
        self,
        collection_name: str,
        section: str,
        limit: int = 10
    ) -> List[DocumentChunk]:
        """Retrieve chunks from a specific document section.
        
        Args:
            collection_name: Qdrant collection name
            section: Document section (beginning/middle/end)
            limit: Maximum number of chunks to retrieve
            
        Returns:
            List of DocumentChunk objects from the section
        """
        # Scroll through collection with filter
        results, _ = self.client.scroll(
            collection_name=collection_name,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="metadata.section",
                        match=MatchValue(value=section)
                    )
                ]
            ),
            limit=limit,
            with_payload=True,
            with_vectors=False
        )
        
        # Convert to DocumentChunk objects
        chunks = []
        for result in results:
            payload = result.payload
            chunk = DocumentChunk(
                chunk_id=payload["chunk_id"],
                document_id=payload["document_id"],
                chunk_index=payload["chunk_index"],
                text=payload["text"],
                metadata=payload["metadata"]
            )
            chunks.append(chunk)
        
        # Sort by chunk_index to maintain document order
        chunks.sort(key=lambda x: x.chunk_index)
        
        return chunks
    
    def collection_exists(self, collection_name: str) -> bool:
        """Check if a collection exists.
        
        Args:
            collection_name: Collection name to check
            
        Returns:
            True if collection exists, False otherwise
        """
        collections = self.client.get_collections().collections
        return collection_name in [c.name for c in collections]
    
    def delete_collection(self, collection_name: str) -> None:
        """Delete a collection and all its data.
        
        Args:
            collection_name: Collection name to delete
        """
        if self.collection_exists(collection_name):
            self.client.delete_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """Get information about a collection.
        
        Args:
            collection_name: Collection name
            
        Returns:
            Dictionary with collection information
        """
        if not self.collection_exists(collection_name):
            raise ValueError(f"Collection {collection_name} does not exist")
        
        collection_info = self.client.get_collection(collection_name)
        
        return {
            "name": collection_name,
            "vectors_count": collection_info.vectors_count,
            "points_count": collection_info.points_count,
            "status": collection_info.status
        }

