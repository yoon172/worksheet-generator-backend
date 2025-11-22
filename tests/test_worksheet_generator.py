"""Tests for worksheet generator service using LangChain and OpenAI."""
import pytest
from unittest.mock import Mock, patch, AsyncMock


class TestWorksheetGenerator:
    """Tests for worksheet generation with LangChain."""
    
    def test_worksheet_generator_can_be_imported(self):
        """Test that worksheet generator can be imported."""
        from app.services.worksheet_generator import WorksheetGenerator
        assert WorksheetGenerator is not None
    
    def test_worksheet_generator_initialization(self):
        """Test that worksheet generator initializes correctly."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        assert generator is not None
        assert generator.api_key == "test-key"
    
    @pytest.mark.asyncio
    async def test_generate_worksheet_returns_correct_structure(self, sample_extracted_text):
        """Test that generate_worksheet returns correct structure."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {
                "source_summary": "Test summary",
                "questions": []
            }
            
            result = await generator.generate_worksheet(
                text=sample_extracted_text,
                num_short=1,
                num_mcq=1,
                num_image=1
            )
            
            assert "source_summary" in result
            assert "questions" in result
    
    @pytest.mark.asyncio
    async def test_generate_short_answer_questions(self, sample_extracted_text):
        """Test generating short answer questions."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {
                "source_summary": "Water cycle content",
                "questions": [
                    {
                        "type": "short",
                        "text": "What is evaporation?",
                        "answer": "Process where liquid becomes vapor"
                    }
                ]
            }
            
            result = await generator.generate_worksheet(
                text=sample_extracted_text,
                num_short=1,
                num_mcq=0,
                num_image=0
            )
            
            assert len(result["questions"]) == 1
            assert result["questions"][0]["type"] == "short"
            assert "text" in result["questions"][0]
            assert "answer" in result["questions"][0]
    
    @pytest.mark.asyncio
    async def test_generate_mcq_questions_with_four_choices(self, sample_extracted_text):
        """Test generating MCQ questions with exactly 4 choices."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {
                "source_summary": "Water cycle content",
                "questions": [
                    {
                        "type": "mcq",
                        "text": "What drives the water cycle?",
                        "choices": ["Moon", "Sun", "Wind", "Gravity"],
                        "answer": "Sun"
                    }
                ]
            }
            
            result = await generator.generate_worksheet(
                text=sample_extracted_text,
                num_short=0,
                num_mcq=1,
                num_image=0
            )
            
            mcq = result["questions"][0]
            assert mcq["type"] == "mcq"
            assert len(mcq["choices"]) == 4
            assert mcq["answer"] in mcq["choices"]
    
    @pytest.mark.asyncio
    async def test_generate_image_questions_with_prompt(self, sample_extracted_text):
        """Test generating image questions with prompts."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {
                "source_summary": "Water cycle content",
                "questions": [
                    {
                        "type": "image",
                        "text": "Label the water cycle diagram",
                        "answer": "Shows evaporation, condensation, precipitation, collection",
                        "image_prompt": "Diagram of the water cycle with arrows"
                    }
                ]
            }
            
            result = await generator.generate_worksheet(
                text=sample_extracted_text,
                num_short=0,
                num_mcq=0,
                num_image=1
            )
            
            image_q = result["questions"][0]
            assert image_q["type"] == "image"
            assert "image_prompt" in image_q
            assert len(image_q["image_prompt"]) > 0
    
    @pytest.mark.asyncio
    async def test_generate_mixed_questions(self, sample_extracted_text):
        """Test generating mixed question types."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {
                "source_summary": "Water cycle content",
                "questions": [
                    {"type": "short", "text": "Q1?", "answer": "A1"},
                    {"type": "short", "text": "Q2?", "answer": "A2"},
                    {"type": "mcq", "text": "Q3?", "choices": ["A", "B", "C", "D"], "answer": "A"},
                    {"type": "image", "text": "Q4?", "answer": "A4", "image_prompt": "Prompt"}
                ]
            }
            
            result = await generator.generate_worksheet(
                text=sample_extracted_text,
                num_short=2,
                num_mcq=1,
                num_image=1
            )
            
            assert len(result["questions"]) == 4
            types = [q["type"] for q in result["questions"]]
            assert types.count("short") == 2
            assert types.count("mcq") == 1
            assert types.count("image") == 1
    
    @pytest.mark.asyncio
    async def test_handles_openai_api_error(self, sample_extracted_text):
        """Test handling OpenAI API errors."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        with patch.object(generator, '_call_openai', new_callable=AsyncMock) as mock_call:
            mock_call.side_effect = Exception("API Error")
            
            with pytest.raises(Exception):
                await generator.generate_worksheet(
                    text=sample_extracted_text,
                    num_short=1,
                    num_mcq=1,
                    num_image=1
                )
    
    def test_build_prompt_includes_question_counts(self, sample_extracted_text):
        """Test that prompt includes question count requirements."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        prompt = generator._build_prompt(
            text=sample_extracted_text,
            num_short=2,
            num_mcq=3,
            num_image=1
        )
        
        assert "2" in prompt  # short answer count
        assert "3" in prompt  # mcq count
        assert "1" in prompt or "image" in prompt.lower()  # image count
        assert "short" in prompt.lower()
        assert "multiple" in prompt.lower() or "choice" in prompt.lower()
    
    def test_build_prompt_includes_source_text(self, sample_extracted_text):
        """Test that prompt includes source text."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        prompt = generator._build_prompt(
            text=sample_extracted_text,
            num_short=1,
            num_mcq=1,
            num_image=1
        )
        
        # Should include some portion of the source text
        assert "water" in prompt.lower() or sample_extracted_text[:50] in prompt
    
    def test_parse_response_validates_structure(self):
        """Test that response parsing validates structure."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        valid_response = {
            "source_summary": "Summary",
            "questions": [
                {"type": "short", "text": "Q?", "answer": "A"}
            ]
        }
        
        result = generator._parse_response(valid_response)
        assert result is not None
        assert "source_summary" in result
        assert "questions" in result
    
    def test_parse_response_handles_invalid_data(self):
        """Test that response parsing handles invalid data."""
        from app.services.worksheet_generator import WorksheetGenerator
        
        generator = WorksheetGenerator(api_key="test-key")
        
        invalid_response = {"invalid": "data"}
        
        with pytest.raises(Exception):
            generator._parse_response(invalid_response)

