"""Worksheet generation endpoint."""
from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.requests import WorksheetRequest
from app.schemas.responses import WorksheetResponse
from app.schemas.questions import Question, QuestionType
from app.services.worksheet_generator import WorksheetGenerator
from app.services.image_service import ImageService
from app.api.dependencies import get_worksheet_generator
from app.core.exceptions import WorksheetGenerationError
from app.config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["worksheet"])


@router.post("/generate-worksheet", response_model=WorksheetResponse)
async def generate_worksheet(
    request: WorksheetRequest,
    worksheet_generator: WorksheetGenerator = Depends(get_worksheet_generator)
) -> WorksheetResponse:
    """Generate a worksheet from extracted text.
    
    Args:
        request: Worksheet generation request with text and question counts
        worksheet_generator: Worksheet generator service dependency
        
    Returns:
        Generated worksheet with questions
        
    Raises:
        WorksheetGenerationError: If generation fails
    """
    try:
        # Generate worksheet using RAG with LangChain + OpenAI
        result = await worksheet_generator.generate_worksheet(
            document_id=request.document_id,
            num_short=request.num_short,
            num_mcq=request.num_mcq,
            num_image=request.num_image
        )
        
        # Initialize image service for generating images
        image_service = ImageService(api_key=settings.openai_api_key)
        
        # Convert to response model and generate images for image questions
        questions = []
        for q in result["questions"]:
            # Generate image if it's an image question
            image_url = None
            if q["type"] == "image" and q.get("image_prompt"):
                logger.info(f"Generating image for prompt: {q['image_prompt'][:100]}...")
                image_url = image_service.generate_image(q["image_prompt"])
                if image_url:
                    logger.info("Image generated successfully")
                else:
                    logger.warning("Image generation failed, continuing without image")
            
            question = Question(
                type=QuestionType(q["type"]),
                text=q["text"],
                answer=q["answer"],
                choices=q.get("choices"),
                image_prompt=q.get("image_prompt"),
                image_url=image_url
            )
            questions.append(question)
        
        return WorksheetResponse(
            source_summary=result["source_summary"],
            questions=questions
        )
    except Exception as e:
        raise WorksheetGenerationError(f"Error generating worksheet: {str(e)}")

