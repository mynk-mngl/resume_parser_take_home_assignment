"""
LLM integration for resume data extraction via Groq API.
"""

import json
import os

from groq import Groq
from pydantic import ValidationError

from app.models import ResumeData
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LLMServiceError(Exception):
    """Raised when LLM extraction fails."""
    pass


# Prompt template for structured extraction
EXTRACTION_PROMPT = """You are an expert resume parser. Extract structured information from the resume text.

Respond with valid JSON matching this schema:
{
    "contact_info": {
        "name": "string or null",
        "email": "string or null",
        "phone": "string or null",
        "location": "string or null",
        "linkedin": "string or null",
        "github": "string or null",
        "website": "string or null"
    },
    "professional_summary": "string or null",
    "work_experience": [
        {
            "company": "string or null",
            "role": "string or null",
            "duration": "string or null",
            "responsibilities": ["string", ...]
        }
    ],
    "education": [
        {
            "degree": "string or null",
            "institution": "string or null",
            "year": "string or null",
            "gpa": "string or null"
        }
    ],
    "skills": ["string", ...],
    "certifications": [
        {
            "name": "string",
            "issuer": "string or null",
            "date": "string or null"
        }
    ],
    "languages": ["string", ...],
    "projects": ["string", ...]
}

Rules:
1. Extract all available information
2. Use null for missing fields
3. Each job should be a separate work_experience entry
4. Include both technical and soft skills
5. Return ONLY valid JSON"""


def get_groq_client() -> Groq:
    """Initialize Groq client with API key from env."""
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key:
        logger.error("GROQ_API_KEY not set")
        raise LLMServiceError("Groq API key not configured")
    
    return Groq(api_key=api_key)


def get_model() -> str:
    """Get model name from env or default."""
    return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def extract_resume_data(text: str, model: str = None) -> ResumeData:
    """Send resume text to LLM and parse structured response."""
    if not text or not text.strip():
        logger.error("Empty text provided")
        raise LLMServiceError("Cannot extract from empty text")
    
    if model is None:
        model = get_model()
    
    logger.info(f"Extracting with model: {model}")
    logger.debug(f"Input length: {len(text)} chars")
    
    try:
        client = get_groq_client()
        
        # Truncate if too long
        max_chars = 15000
        if len(text) > max_chars:
            logger.warning(f"Truncating from {len(text)} to {max_chars} chars")
            text = text[:max_chars] + "\n\n[truncated]"
        
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": EXTRACTION_PROMPT},
                {"role": "user", "content": f"Extract from this resume:\n\n{text}"}
            ],
            temperature=0.1,
            max_tokens=2000,
        )
        
        response_text = response.choices[0].message.content
        logger.debug(f"Response length: {len(response_text)} chars")
        
        extracted = parse_llm_response(response_text)
        logger.info("Extraction complete")
        return extracted
        
    except LLMServiceError:
        raise
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        raise LLMServiceError(f"Failed to extract: {e}")


def parse_llm_response(response_text: str) -> ResumeData:
    """Parse JSON response from LLM into ResumeData model."""
    try:
        # Strip markdown code blocks if present
        clean = response_text.strip()
        if clean.startswith("```json"):
            clean = clean[7:]
        elif clean.startswith("```"):
            clean = clean[3:]
        if clean.endswith("```"):
            clean = clean[:-3]
        clean = clean.strip()
        
        data = json.loads(clean)
        return ResumeData.model_validate(data)
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        logger.debug(f"Raw response: {response_text[:500]}...")
        raise LLMServiceError(f"Invalid JSON from LLM: {e}")
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise LLMServiceError(f"Response schema mismatch: {e}")
