"""
Pydantic models for API request/response schemas.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """Contact details from resume."""
    name: Optional[str] = Field(None)
    email: Optional[str] = Field(None)
    phone: Optional[str] = Field(None)
    location: Optional[str] = Field(None)
    linkedin: Optional[str] = Field(None)
    github: Optional[str] = Field(None)
    website: Optional[str] = Field(None)


class WorkExperience(BaseModel):
    """Single job/position entry."""
    company: Optional[str] = Field(None)
    role: Optional[str] = Field(None)
    duration: Optional[str] = Field(None)
    responsibilities: list[str] = Field(default_factory=list)


class Education(BaseModel):
    """Education entry."""
    degree: Optional[str] = Field(None)
    institution: Optional[str] = Field(None)
    year: Optional[str] = Field(None)
    gpa: Optional[str] = Field(None)


class Certification(BaseModel):
    """Certification entry."""
    name: str = Field(...)
    issuer: Optional[str] = Field(None)
    date: Optional[str] = Field(None)


class ResumeData(BaseModel):
    """All extracted resume fields."""
    contact_info: ContactInfo = Field(default_factory=ContactInfo)
    professional_summary: Optional[str] = Field(None)
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)


class ResumeResponse(BaseModel):
    """API response with extracted data."""
    document_id: str = Field(...)
    filename: str = Field(...)
    data: ResumeData = Field(...)
    raw_text: Optional[str] = Field(None)


class ErrorResponse(BaseModel):
    """Standard error format."""
    detail: str = Field(...)
    error_code: Optional[str] = Field(None)
