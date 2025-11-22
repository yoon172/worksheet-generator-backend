# AI Worksheet Generator - Backend

FastAPI backend for generating educational worksheets using LangChain and OpenAI.

## Features

- **File Upload & OCR**: Upload PDFs and images to extract text
- **AI Question Generation**: Generate three types of questions using OpenAI:
  - Short answer questions
  - Multiple choice questions (4 options)
  - Image-based questions with prompts
- **REST API**: Clean API endpoints for frontend integration
- **Test-Driven Development**: Comprehensive test suite with >90% coverage

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=your_actual_api_key_here
```

### 3. Run Tests

```bash
pytest
```

### 4. Run Development Server

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Health Check
```
GET /api/health
```

### Upload File
```
POST /api/upload
Content-Type: multipart/form-data

Body: file (PDF, PNG, JPG, JPEG)
Response: { "extracted_text": "..." }
```

### Generate Worksheet
```
POST /api/generate-worksheet
Content-Type: application/json

Body:
{
  "extracted_text": "Content to generate questions from...",
  "num_short": 2,
  "num_mcq": 3,
  "num_image": 1
}

Response:
{
  "source_summary": "Brief summary...",
  "questions": [
    {
      "type": "short|mcq|image",
      "text": "Question text",
      "answer": "Answer",
      "choices": ["A", "B", "C", "D"],  // MCQ only
      "image_prompt": "..."  // Image questions only
    }
  ]
}
```

## Testing

The project follows Test-Driven Development (TDD) methodology:

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api_endpoints.py

# Run with verbose output
pytest -v
```

## Project Structure

```
worksheet-generator-backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── models.py            # Pydantic models
│   └── services/
│       ├── __init__.py
│       ├── ocr_service.py          # OCR text extraction
│       └── worksheet_generator.py  # LangChain + OpenAI
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Test fixtures
│   ├── test_api_endpoints.py      # API endpoint tests
│   ├── test_ocr_service.py        # OCR service tests
│   └── test_worksheet_generator.py # Generator tests
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md
```

## Development

### Code Quality

```bash
# Format code
black app/ tests/

# Lint code
flake8 app/ tests/

# Type checking
mypy app/
```

### Adding New Features

1. Write tests first (TDD approach)
2. Run tests to see them fail (Red)
3. Implement minimal code to pass tests (Green)
4. Refactor and improve code quality (Refactor)
5. Ensure all tests pass

## OCR Service

Currently using a **mock implementation** that returns sample educational content. To integrate real OCR:

1. For PDFs: Use PyPDF2 for text extraction
2. For images: Use Tesseract OCR or cloud OCR services (Google Cloud Vision, AWS Textract)
3. Update `app/services/ocr_service.py` with actual implementation

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| OPENAI_API_KEY | OpenAI API key (required) | - |
| OPENAI_MODEL | OpenAI model to use | gpt-4o-mini |
| ENVIRONMENT | Environment (development/production) | development |
| DEBUG | Enable debug mode | True |
| ALLOWED_ORIGINS | CORS allowed origins | http://localhost:5173,http://localhost:3000 |
| MAX_FILE_SIZE_MB | Max upload file size in MB | 100 |
| ALLOWED_FILE_TYPES | Allowed file extensions | .pdf,.png,.jpg,.jpeg,.txt,.doc,.docx |

## License

MIT

