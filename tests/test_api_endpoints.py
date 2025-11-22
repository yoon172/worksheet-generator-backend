"""Tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from io import BytesIO


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_check_returns_200(self, client: TestClient):
        """Test that health check returns 200 status."""
        response = client.get("/api/health")
        assert response.status_code == 200
    
    def test_health_check_returns_correct_structure(self, client: TestClient):
        """Test that health check returns correct JSON structure."""
        response = client.get("/api/health")
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert data["status"] == "healthy"


class TestGenerateWorksheetEndpoint:
    """Tests for worksheet generation endpoint."""
    
    def test_generate_worksheet_returns_200(self, client: TestClient, sample_extracted_text):
        """Test that generating worksheet returns 200."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 2,
            "num_mcq": 2,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        assert response.status_code == 200
    
    def test_generate_worksheet_returns_correct_structure(self, client: TestClient, sample_extracted_text):
        """Test that worksheet response has correct structure."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 1,
            "num_mcq": 1,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        data = response.json()
        
        assert "source_summary" in data
        assert "questions" in data
        assert isinstance(data["source_summary"], str)
        assert isinstance(data["questions"], list)
    
    def test_generate_worksheet_returns_correct_number_of_questions(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that correct number of questions are generated."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 2,
            "num_mcq": 3,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        data = response.json()
        questions = data["questions"]
        
        short_questions = [q for q in questions if q["type"] == "short"]
        mcq_questions = [q for q in questions if q["type"] == "mcq"]
        image_questions = [q for q in questions if q["type"] == "image"]
        
        assert len(short_questions) == 2
        assert len(mcq_questions) == 3
        assert len(image_questions) == 1
    
    def test_generate_worksheet_mcq_has_four_choices(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that MCQ questions have exactly 4 choices."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 0,
            "num_mcq": 2,
            "num_image": 0
        }
        response = client.post("/api/generate-worksheet", json=payload)
        data = response.json()
        
        for question in data["questions"]:
            if question["type"] == "mcq":
                assert "choices" in question
                assert len(question["choices"]) == 4
                assert "answer" in question
                assert question["answer"] in question["choices"]
    
    def test_generate_worksheet_image_has_prompt(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that image questions have image_prompt field."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 0,
            "num_mcq": 0,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        data = response.json()
        
        for question in data["questions"]:
            if question["type"] == "image":
                assert "image_prompt" in question
                assert isinstance(question["image_prompt"], str)
                assert len(question["image_prompt"]) > 0
    
    def test_generate_worksheet_with_empty_text_returns_422(self, client: TestClient):
        """Test that empty text returns 422."""
        payload = {
            "extracted_text": "",
            "num_short": 1,
            "num_mcq": 1,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        assert response.status_code == 422
    
    def test_generate_worksheet_with_short_text_returns_422(self, client: TestClient):
        """Test that too short text returns 422."""
        payload = {
            "extracted_text": "short",
            "num_short": 1,
            "num_mcq": 1,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        assert response.status_code == 422
    
    def test_generate_worksheet_with_negative_counts_returns_422(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that negative question counts return 422."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": -1,
            "num_mcq": 1,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        assert response.status_code == 422
    
    def test_generate_worksheet_with_zero_questions_returns_200(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that zero question counts are valid."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 0,
            "num_mcq": 0,
            "num_image": 0
        }
        response = client.post("/api/generate-worksheet", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert len(data["questions"]) == 0
    
    def test_generate_worksheet_validates_question_structure(
        self, client: TestClient, sample_extracted_text
    ):
        """Test that all questions have required fields."""
        payload = {
            "extracted_text": sample_extracted_text,
            "num_short": 1,
            "num_mcq": 1,
            "num_image": 1
        }
        response = client.post("/api/generate-worksheet", json=payload)
        data = response.json()
        
        for question in data["questions"]:
            assert "type" in question
            assert "text" in question
            assert "answer" in question
            assert question["type"] in ["short", "mcq", "image"]


class TestCORSConfiguration:
    """Tests for CORS configuration."""
    
    def test_cors_headers_present(self, client: TestClient):
        """Test that CORS headers are present in response."""
        response = client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET"
            }
        )
        assert "access-control-allow-origin" in response.headers
    
    def test_cors_allows_configured_origins(self, client: TestClient):
        """Test that configured origins are allowed."""
        response = client.get(
            "/api/health",
            headers={"Origin": "http://localhost:5173"}
        )
        assert response.headers.get("access-control-allow-origin") in [
            "http://localhost:5173",
            "*"
        ]

