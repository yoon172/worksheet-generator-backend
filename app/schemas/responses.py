"""Response schemas."""
from pydantic import BaseModel, Field, ConfigDict
from typing import List
from app.schemas.questions import Question


class WorksheetResponse(BaseModel):
    """Response model for generated worksheet."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "source_summary": "Content about the water cycle and its processes",
                "questions": [
                    {
                        "type": "short",
                        "text": "Describe the process of evaporation.",
                        "answer": "Evaporation is when water turns into vapor..."
                    }
                ]
            }
        }
    )
    
    source_summary: str = Field(..., min_length=1)
    questions: List[Question]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str = "1.0.0"

