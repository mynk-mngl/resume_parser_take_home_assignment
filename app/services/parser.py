"""
PDF and DOCX text extraction utilities.
"""

import os
import uuid
from pathlib import Path
from typing import BinaryIO

import fitz  # PyMuPDF
from docx import Document

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ParserError(Exception):
    """Raised when file parsing fails."""
    pass


def extract_text_from_pdf(file: BinaryIO) -> str:
    """Extract all text from a PDF file."""
    try:
        pdf_bytes = file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        text_content = []
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text.strip():
                text_content.append(page_text)
            logger.debug(f"Extracted page {page_num + 1}")
        
        doc.close()
        
        full_text = "\n\n".join(text_content)
        logger.info(f"PDF extracted: {len(full_text)} chars")
        
        return full_text
        
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise ParserError(f"Failed to parse PDF: {e}")


def extract_text_from_docx(file: BinaryIO) -> str:
    """Extract all text from a DOCX file."""
    try:
        doc = Document(file)
        text_content = []
        
        # Get paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_content.append(para.text)
        
        # Get table content
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_content.append(" | ".join(row_text))
        
        full_text = "\n".join(text_content)
        logger.info(f"DOCX extracted: {len(full_text)} chars")
        
        return full_text
        
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        raise ParserError(f"Failed to parse DOCX: {e}")


def extract_text(file: BinaryIO, filename: str) -> str:
    """Extract text based on file extension."""
    extension = Path(filename).suffix.lower()
    logger.info(f"Processing: {filename} ({extension})")
    
    if extension == ".pdf":
        return extract_text_from_pdf(file)
    elif extension in [".docx", ".doc"]:
        if extension == ".doc":
            logger.warning(".doc format may not parse correctly")
        return extract_text_from_docx(file)
    else:
        raise ParserError(f"Unsupported file type: {extension}")


def save_uploaded_file(file: BinaryIO, filename: str, upload_dir: str = "data/uploads") -> str:
    """Save uploaded file to disk with unique name."""
    os.makedirs(upload_dir, exist_ok=True)
    
    unique_filename = f"{uuid.uuid4().hex}_{filename}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    file.seek(0)
    with open(file_path, "wb") as f:
        f.write(file.read())
    
    logger.info(f"Saved file: {file_path}")
    return file_path
