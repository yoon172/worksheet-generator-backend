"""Request schemas."""
from pydantic import BaseModel, Field, ConfigDict


class WorksheetRequest(BaseModel):
    """Request model for worksheet generation."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "document_id": "doc123",
                "num_short": 2,
                "num_mcq": 3,
                "num_image": 1
            }
        }
    )
    
    document_id: str = Field(..., min_length=1, description="Document ID from upload")
    num_short: int = Field(default=2, ge=0, le=10)
    num_mcq: int = Field(default=2, ge=0, le=10)
    num_image: int = Field(default=1, ge=0, le=10)

