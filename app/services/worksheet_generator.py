"""Worksheet Generator using LangChain and OpenAI with RAG."""
from typing import Dict, Any, List
import logging
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.questions import QuestionSchema, WorksheetSchema
from app.schemas.document import DocumentChunk
from app.prompts.system_prompts import WORKSHEET_GENERATOR_SYSTEM_PROMPT
from app.prompts.worksheet_prompts import WORKSHEET_USER_PROMPT
from app.config import settings

logger = logging.getLogger(__name__)


class WorksheetGenerator:
    """Generate educational worksheets using RAG with section-based coverage."""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """Initialize worksheet generator.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model to use
        """
        self.api_key = api_key
        self.model = model
        self.llm = ChatOpenAI(
            api_key=api_key,
            model=model,
            temperature=0.7
        )
        self.parser = PydanticOutputParser(pydantic_object=WorksheetSchema)
        
        # Import here to avoid circular dependencies
        from app.services.vector_service import VectorService
        self.vector_service = VectorService()
    
    async def generate_worksheet(
        self,
        document_id: str,
        num_short: int = 2,
        num_mcq: int = 2,
        num_image: int = 1
    ) -> Dict[str, Any]:
        """Generate a worksheet from document using RAG.
        
        Args:
            document_id: Document ID to generate questions from
            num_short: Number of short answer questions
            num_mcq: Number of multiple choice questions
            num_image: Number of image-based questions
            
        Returns:
            Dictionary with source_summary and questions
        """
        # Get collection name
        collection_name = f"{settings.qdrant_collection_prefix}_{document_id}"
        
        # Verify collection exists
        if not self.vector_service.collection_exists(collection_name):
            raise ValueError(f"Document {document_id} not found")
        
        # Retrieve chunks from different sections for comprehensive coverage
        chunks_by_section = await self._retrieve_chunks_by_sections(
            collection_name,
            num_short + num_mcq + num_image
        )
        
        # Build context from chunks
        context_text = self._build_context_from_chunks(chunks_by_section)
        
        # Generate worksheet
        prompt = self._build_prompt(context_text, num_short, num_mcq, num_image)
        result = await self._call_openai(prompt)
        return self._parse_response(result)
    
    async def _retrieve_chunks_by_sections(
        self,
        collection_name: str,
        total_questions: int
    ) -> Dict[str, List[DocumentChunk]]:
        """Retrieve chunks from beginning, middle, and end sections.
        
        Args:
            collection_name: Qdrant collection name
            total_questions: Total number of questions to generate
            
        Returns:
            Dictionary mapping section names to chunks
        """
        # Distribute retrieval across sections
        # Each section gets proportional chunks based on total questions
        chunks_per_section = max(3, total_questions // 2)  # At least 3 chunks per section
        
        sections = ["beginning", "middle", "end"]
        chunks_by_section = {}
        
        for section in sections:
            try:
                chunks = await self.vector_service.get_chunks_by_section(
                    collection_name=collection_name,
                    section=section,
                    limit=chunks_per_section
                )
                chunks_by_section[section] = chunks
                logger.info(f"Retrieved {len(chunks)} chunks from {section}")
            except Exception as e:
                logger.warning(f"Error retrieving {section} chunks: {e}")
                chunks_by_section[section] = []
        
        return chunks_by_section
    
    def _build_context_from_chunks(
        self,
        chunks_by_section: Dict[str, List[DocumentChunk]]
    ) -> str:
        """Build context text from chunks across sections.
        
        Args:
            chunks_by_section: Chunks organized by section
            
        Returns:
            Combined context text
        """
        context_parts = []
        
        for section in ["beginning", "middle", "end"]:
            chunks = chunks_by_section.get(section, [])
            if chunks:
                section_text = "\n\n".join(chunk.text for chunk in chunks)
                context_parts.append(f"=== Document Section: {section.upper()} ===\n{section_text}")
        
        full_context = "\n\n".join(context_parts)
        
        # Limit total context to avoid token limits (approximately 6000 tokens)
        max_chars = 24000  # Roughly 6000 tokens
        if len(full_context) > max_chars:
            logger.info(f"Truncating context from {len(full_context)} to {max_chars} chars")
            full_context = full_context[:max_chars] + "\n\n[Content truncated for length]"
        
        return full_context
    
    def _build_prompt(
        self,
        text: str,
        num_short: int,
        num_mcq: int,
        num_image: int
    ) -> str:
        """Build prompt for OpenAI.
        
        Args:
            text: Source text
            num_short: Number of short answer questions
            num_mcq: Number of multiple choice questions
            num_image: Number of image-based questions
            
        Returns:
            Formatted prompt string
        """
        format_instructions = self.parser.get_format_instructions()
        
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", WORKSHEET_GENERATOR_SYSTEM_PROMPT),
            ("user", WORKSHEET_USER_PROMPT)
        ])
        
        prompt = prompt_template.format_messages(
            format_instructions=format_instructions,
            text=text,  # Context already limited in _build_context_from_chunks
            num_short=num_short,
            num_mcq=num_mcq,
            num_image=num_image
        )
        
        return prompt[0].content + "\n\n" + prompt[1].content
    
    async def _call_openai(self, prompt: str) -> Dict[str, Any]:
        """Call OpenAI API with prompt.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Parsed response dictionary
        """
        try:
            messages = [{"role": "user", "content": prompt}]
            response = await self.llm.ainvoke(messages)
            
            # Parse the response content as JSON
            content = response.content
            result = self.parser.parse(content)
            
            return result.model_dump()
        except Exception as e:
            # Re-raise for testing purposes
            raise e
    
    def _parse_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse and validate OpenAI response.
        
        Args:
            response: Raw response from OpenAI
            
        Returns:
            Validated response dictionary
            
        Raises:
            Exception: If response structure is invalid
        """
        if "source_summary" not in response or "questions" not in response:
            raise Exception("Invalid response structure: missing required fields")
        
        # Validate questions
        for question in response["questions"]:
            if "type" not in question or "text" not in question or "answer" not in question:
                raise Exception("Invalid question structure")
            
            # Validate MCQ has 4 choices
            if question["type"] == "mcq":
                if "choices" not in question or len(question["choices"]) != 4:
                    raise Exception("MCQ must have exactly 4 choices")
            
            # Validate image question has prompt
            if question["type"] == "image":
                if "image_prompt" not in question or not question["image_prompt"]:
                    raise Exception("Image question must have image_prompt")
        
        return response
