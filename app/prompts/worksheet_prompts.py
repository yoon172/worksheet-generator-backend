"""Worksheet generation prompt templates."""

WORKSHEET_USER_PROMPT = """Based on the following educational content, create a practice worksheet.

Content:
{text}

Generate:
- {num_short} short answer questions
- {num_mcq} multiple choice questions (each with exactly 4 choices)
- {num_image} image-based questions (with image prompts)

Also provide a brief 1-2 sentence summary of the source content.

Ensure all questions are directly based on the provided content and are educationally valuable."""

