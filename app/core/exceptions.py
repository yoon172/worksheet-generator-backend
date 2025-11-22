"""Custom exceptions and global exception handlers."""
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi import Request


class FileValidationError(HTTPException):
    """Exception raised when file validation fails."""
    
    def __init__(self, detail: str):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class FileSizeExceededError(HTTPException):
    """Exception raised when file size exceeds limit."""
    
    def __init__(self, detail: str):
        super().__init__(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=detail)


class WorksheetGenerationError(HTTPException):
    """Exception raised when worksheet generation fails."""
    
    def __init__(self, detail: str):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler for unhandled exceptions."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred"}
    )

