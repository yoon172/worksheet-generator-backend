"""Streaming file upload endpoint with WebSocket progress updates."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
import os
import logging
from uuid import uuid4
from typing import Dict, Any
import json

from app.config import settings
from app.services.ocr_service import OCRService
from app.services.chunking_service import ChunkingService
from app.services.vector_service import VectorService
from app.api.dependencies import (
    get_ocr_service,
    get_chunking_service,
    get_vector_service
)
from app.core.exceptions import FileValidationError, FileSizeExceededError

router = APIRouter(tags=["upload"])
logger = logging.getLogger(__name__)


async def send_progress(websocket: WebSocket, stage: str, progress: float, message: str = ""):
    """Send progress update to client.
    
    Args:
        websocket: WebSocket connection
        stage: Current processing stage
        progress: Progress percentage (0-1)
        message: Optional status message
    """
    await websocket.send_json({
        "stage": stage,
        "progress": progress,
        "message": message
    })


@router.websocket("/ws/upload")
async def upload_file_stream(
    websocket: WebSocket,
    ocr_service: OCRService = Depends(get_ocr_service),
    chunking_service: ChunkingService = Depends(get_chunking_service),
    vector_service: VectorService = Depends(get_vector_service)
):
    """Stream file upload with real-time progress updates.
    
    WebSocket Protocol:
    
    Client sends:
    1. JSON metadata: {"filename": "...", "file_size": 12345}
    2. Binary file data in chunks
    3. "END" message when complete
    
    Server sends progress updates:
    - {"stage": "uploading", "progress": 0.5, "message": "Uploading..."}
    - {"stage": "extracting", "progress": 0.0, "message": "Extracting text..."}
    - {"stage": "chunking", "progress": 0.5, "message": "Creating chunks..."}
    - {"stage": "vectorizing", "progress": 0.7, "message": "Processing vectors..."}
    - {"stage": "complete", "document_id": "...", "total_chunks": 10}
    - {"stage": "error", "message": "Error description"}
    """
    await websocket.accept()
    
    try:
        # Step 1: Receive file metadata
        metadata_raw = await websocket.receive_text()
        metadata = json.loads(metadata_raw)
        
        filename = metadata.get("filename", "unknown.pdf")
        expected_size = metadata.get("file_size", 0)
        
        logger.info(f"Starting upload: {filename} ({expected_size} bytes)")
        
        # Validate file type
        file_ext = os.path.splitext(filename)[1].lower()
        if file_ext not in settings.allowed_file_types_list:
            await websocket.send_json({
                "stage": "error",
                "message": f"File type {file_ext} not supported. Allowed: {', '.join(settings.allowed_file_types_list)}"
            })
            await websocket.close()
            return
        
        # Validate file size
        if expected_size > settings.max_file_size_bytes:
            await websocket.send_json({
                "stage": "error",
                "message": f"File size {expected_size/1024/1024:.1f}MB exceeds limit of {settings.max_file_size_mb}MB"
            })
            await websocket.close()
            return
        
        # Step 2: Receive file data in chunks
        await send_progress(websocket, "uploading", 0.0, "Starting upload...")
        
        file_chunks = []
        total_received = 0
        
        while True:
            data = await websocket.receive()
            
            if "text" in data and data["text"] == "END":
                # Upload complete
                break
            
            if "bytes" in data:
                chunk = data["bytes"]
                file_chunks.append(chunk)
                total_received += len(chunk)
                
                # Send upload progress
                progress = min(total_received / expected_size, 1.0) if expected_size > 0 else 0.5
                await send_progress(
                    websocket,
                    "uploading",
                    progress,
                    f"Uploaded {total_received/1024/1024:.1f}MB"
                )
        
        # Combine all chunks
        file_data = b"".join(file_chunks)
        logger.info(f"Upload complete: {len(file_data)} bytes received")
        
        # Step 3: Extract text (OCR)
        await send_progress(websocket, "extracting", 0.0, "Extracting text from document...")
        
        from io import BytesIO
        file_stream = BytesIO(file_data)
        extracted_text = ocr_service.extract_text(file_stream, filename)
        
        logger.info(f"Extracted {len(extracted_text)} characters")
        await send_progress(websocket, "extracting", 1.0, f"Extracted {len(extracted_text)} characters")
        
        # Generate document ID
        document_id = str(uuid4())
        
        # Step 4: Chunk document
        await send_progress(websocket, "chunking", 0.0, "Creating document chunks...")
        
        chunks = chunking_service.chunk_document(
            text=extracted_text,
            document_id=document_id,
            filename=filename
        )
        
        logger.info(f"Created {len(chunks)} chunks")
        await send_progress(websocket, "chunking", 1.0, f"Created {len(chunks)} chunks")
        
        # Step 5: Create vector collection
        await send_progress(websocket, "vectorizing", 0.0, "Creating vector collection...")
        
        collection_name = await vector_service.create_collection(document_id)
        logger.info(f"Created collection: {collection_name}")
        
        # Step 6: Vectorize and store in batches (for progress updates)
        batch_size = 10  # Process 10 chunks at a time
        total_chunks = len(chunks)
        
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i:i+batch_size]
            batch_num = i // batch_size + 1
            total_batches = (total_chunks + batch_size - 1) // batch_size
            
            # Store batch
            await vector_service.store_chunks(batch, collection_name)
            
            # Update progress
            progress = min((i + batch_size) / total_chunks, 1.0)
            await send_progress(
                websocket,
                "vectorizing",
                progress,
                f"Processing batch {batch_num}/{total_batches} ({i+len(batch)}/{total_chunks} chunks)"
            )
            
            logger.info(f"Vectorized batch {batch_num}/{total_batches}")
        
        # Step 7: Complete
        await websocket.send_json({
            "stage": "complete",
            "document_id": document_id,
            "filename": filename,
            "total_chunks": total_chunks,
            "message": f"Document processed successfully with {total_chunks} chunks"
        })
        
        logger.info(f"Upload pipeline complete for document {document_id}")
        
    except WebSocketDisconnect:
        logger.info("Client disconnected during upload")
    except Exception as e:
        logger.error(f"Error during upload: {str(e)}", exc_info=True)
        try:
            await websocket.send_json({
                "stage": "error",
                "message": f"Error processing file: {str(e)}"
            })
        except:
            pass
    finally:
        try:
            await websocket.close()
        except:
            pass

