"""Pytest configuration and fixtures."""
import pytest
from fastapi.testclient import TestClient
from typing import Generator
from unittest.mock import AsyncMock, patch
import os


@pytest.fixture(scope="session", autouse=True)
def set_test_env():
    """Set test environment variables."""
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    os.environ["OPENAI_MODEL"] = "gpt-4o-mini"
    os.environ["ENVIRONMENT"] = "test"
    os.environ["DEBUG"] = "False"


@pytest.fixture
def mock_worksheet_generator():
    """Mock the worksheet generator for API tests."""
    from app.services.worksheet_generator import WorksheetGenerator
    from app.api.dependencies import get_worksheet_generator
    from app.main import app
    
    async def mock_generate(text, num_short=0, num_mcq=0, num_image=0):
        questions = []
        
        # Generate short questions
        for i in range(num_short):
            questions.append({
                "type": "short",
                "text": f"Short answer question {i+1}?",
                "answer": f"Answer to short question {i+1}"
            })
        
        # Generate MCQ questions
        for i in range(num_mcq):
            questions.append({
                "type": "mcq",
                "text": f"MCQ question {i+1}?",
                "choices": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Option A"
            })
        
        # Generate image questions
        for i in range(num_image):
            questions.append({
                "type": "image",
                "text": f"Image question {i+1}?",
                "answer": f"Answer to image question {i+1}",
                "image_prompt": f"Image prompt for question {i+1}"
            })
        
        return {
            "source_summary": "This is a test summary of the content.",
            "questions": questions
        }
    
    # Create a mock generator instance
    mock_gen = WorksheetGenerator(api_key="test-key")
    mock_gen.generate_worksheet = AsyncMock(side_effect=mock_generate)
    
    # Override the dependency
    def get_mock_generator():
        return mock_gen
    
    app.dependency_overrides[get_worksheet_generator] = get_mock_generator
    
    yield mock_gen
    
    # Clean up
    app.dependency_overrides.clear()


@pytest.fixture
def client(mock_worksheet_generator) -> Generator[TestClient, None, None]:
    """Create test client."""
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_pdf_file():
    """Create a sample PDF file for testing."""
    from io import BytesIO
    content = b"%PDF-1.4\n%Test PDF content"
    return ("test.pdf", BytesIO(content), "application/pdf")


@pytest.fixture
def sample_image_file():
    """Create a sample image file for testing."""
    from io import BytesIO
    from PIL import Image
    
    img = Image.new('RGB', (100, 100), color='white')
    img_byte_arr = BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    
    return ("test.png", img_byte_arr, "image/png")


@pytest.fixture
def sample_extracted_text():
    """Sample extracted text for testing."""
    return """
    The Water Cycle
    
    The water cycle, also known as the hydrologic cycle, describes the continuous 
    movement of water on, above, and below the surface of the Earth. The main 
    processes involved in the water cycle are:
    
    1. Evaporation: Water changes from liquid to vapor
    2. Condensation: Water vapor cools and changes back to liquid
    3. Precipitation: Water falls from clouds as rain, snow, sleet, or hail
    4. Collection: Water collects in oceans, rivers, and lakes
    
    The sun provides the energy that drives the water cycle. Solar radiation 
    causes water from oceans, lakes, and rivers to evaporate into the atmosphere.
    """


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    return {
        "source_summary": "This content covers the water cycle and its main processes.",
        "questions": [
            {
                "type": "short",
                "text": "Describe the process of evaporation in the water cycle.",
                "answer": "Evaporation is when water changes from liquid to vapor due to heat energy from the sun."
            },
            {
                "type": "mcq",
                "text": "What provides the energy that drives the water cycle?",
                "choices": ["The moon", "The sun", "Wind", "Gravity"],
                "answer": "The sun"
            },
            {
                "type": "image",
                "text": "Draw and label the main stages of the water cycle.",
                "answer": "Diagram should show evaporation, condensation, precipitation, and collection.",
                "image_prompt": "A circular diagram showing the water cycle with arrows connecting evaporation from water bodies, condensation in clouds, precipitation falling as rain, and collection in bodies of water."
            }
        ]
    }
