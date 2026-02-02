"""
Main FastAPI application - handles resume upload and parsing endpoints.
"""

import json
import os
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.models import ErrorResponse, ResumeData, ResumeResponse
from app.services.llm_service import LLMServiceError, extract_resume_data
from app.services.parser import ParserError, extract_text, save_uploaded_file
from app.utils.logger import get_logger

load_dotenv()

logger = get_logger(__name__)

app = FastAPI(
    title="Resume Parser API",
    description="Extract structured data from PDF/DOCX resumes using LLM",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory cache + file persistence
RESUME_STORAGE: dict[str, dict] = {}
STORAGE_DIR = Path("data/storage")


def ensure_storage_dir():
    """Create storage directory if needed."""
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def save_resume_data(document_id: str, filename: str, data: ResumeData, raw_text: Optional[str] = None):
    """Persist extracted resume data to memory and disk."""
    RESUME_STORAGE[document_id] = {
        "document_id": document_id,
        "filename": filename,
        "data": data.model_dump(),
        "raw_text": raw_text,
    }
    
    ensure_storage_dir()
    storage_file = STORAGE_DIR / f"{document_id}.json"
    with open(storage_file, "w", encoding="utf-8") as f:
        json.dump(RESUME_STORAGE[document_id], f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved resume data: {document_id}")


def load_resume_data(document_id: str) -> Optional[dict]:
    """Load resume data from cache or disk."""
    if document_id in RESUME_STORAGE:
        return RESUME_STORAGE[document_id]
    
    storage_file = STORAGE_DIR / f"{document_id}.json"
    if storage_file.exists():
        with open(storage_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            RESUME_STORAGE[document_id] = data
            return data
    
    return None


@app.get("/", tags=["Health"])
async def root():
    """Health check."""
    return {"status": "ok", "message": "Resume Parser API is running"}


@app.post(
    "/api/upload",
    response_model=ResumeResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file or request"},
        500: {"model": ErrorResponse, "description": "Processing error"},
    },
    tags=["Resume"],
    summary="Upload and parse resume",
    description="Upload PDF/DOCX file and extract structured information.",
)
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)")
):
    """Handle resume upload, extract text, and parse with LLM."""
    logger.info(f"Received file: {file.filename}")
    
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )
    
    allowed_extensions = [".pdf", ".docx", ".doc"]
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}",
        )
    
    # Check file size (10MB max)
    max_size = 10 * 1024 * 1024
    file_content = await file.read()
    
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File too large. Max size is 10MB.",
        )
    
    if len(file_content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty.",
        )
    
    try:
        await file.seek(0)
        save_uploaded_file(file.file, file.filename)
        
        await file.seek(0)
        raw_text = extract_text(file.file, file.filename)
        
        if not raw_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text. File may be empty or image-only.",
            )
        
        resume_data = extract_resume_data(raw_text)
        document_id = uuid.uuid4().hex
        save_resume_data(document_id, file.filename, resume_data, raw_text)
        
        logger.info(f"Processed: {file.filename} -> {document_id}")
        
        return ResumeResponse(
            document_id=document_id,
            filename=file.filename,
            data=resume_data,
        )
        
    except ParserError as e:
        logger.error(f"Parser error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except LLMServiceError as e:
        logger.error(f"LLM error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract: {e}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred.",
        )


@app.get(
    "/api/resume/{document_id}",
    response_model=ResumeResponse,
    responses={404: {"model": ErrorResponse, "description": "Not found"}},
    tags=["Resume"],
    summary="Get parsed resume",
    description="Retrieve previously parsed resume by ID.",
)
async def get_resume(document_id: str):
    """Fetch stored resume data by document ID."""
    logger.info(f"Fetching resume: {document_id}")
    
    data = load_resume_data(document_id)
    
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume not found: {document_id}",
        )
    
    return ResumeResponse(
        document_id=data["document_id"],
        filename=data["filename"],
        data=ResumeData.model_validate(data["data"]),
    )


@app.get("/api/resumes", tags=["Resume"], summary="List all resumes")
async def list_resumes():
    """Get list of all stored resume IDs."""
    ensure_storage_dir()
    
    resumes = []
    for storage_file in STORAGE_DIR.glob("*.json"):
        try:
            with open(storage_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                resumes.append({
                    "document_id": data["document_id"],
                    "filename": data["filename"],
                })
        except Exception as e:
            logger.warning(f"Failed to load {storage_file}: {e}")
    
    return {"count": len(resumes), "resumes": resumes}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Catch-all for unhandled exceptions."""
    logger.exception(f"Unhandled: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
