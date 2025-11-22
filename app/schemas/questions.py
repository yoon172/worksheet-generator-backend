"""Question-related schemas."""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from enum import Enum


class QuestionType(str, Enum):
    """Question type enum."""
    SHORT = "short"
    MCQ = "mcq"
    IMAGE = "image"


class QuestionSchema(BaseModel):
    """Schema for a single question (used internally for LLM parsing)."""
    type: str = Field(description="Type of question: 'short', 'mcq', or 'image'")
    text: str = Field(description="The question text")
    answer: str = Field(description="The correct answer")
    choices: Optional[List[str]] = Field(default=None, description="Four choices for MCQ questions only")
    image_prompt: Optional[str] = Field(default=None, description="Image description prompt for image questions only")
    image_url: Optional[str] = Field(default=None, description="Generated image URL for image questions")


class WorksheetSchema(BaseModel):
    """Schema for the complete worksheet (used internally for LLM parsing)."""
    source_summary: str = Field(description="Brief 1-2 sentence summary of the source content")
    questions: List[QuestionSchema] = Field(description="List of generated questions")


class Question(BaseModel):
    """Question model (API response model)."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "type": "mcq",
                "text": "What is the capital of France?",
                "choices": ["London", "Berlin", "Paris", "Madrid"],
                "answer": "Paris"
            }
        }
    )
    
    type: QuestionType
    text: str = Field(..., min_length=1)
    choices: Optional[List[str]] = Field(None, min_length=4, max_length=4)
    answer: str = Field(..., min_length=1)
    image_prompt: Optional[str] = None
    image_url: Optional[str] = None

