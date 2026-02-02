# Resume Parser

Parse PDF/DOCX resumes and extract structured data using LLM.

## Features

- Upload PDF or DOCX files
- Extract contact info, work experience, education, skills, etc.
- REST API with FastAPI
- Web UI with Streamlit
- Groq API for fast LLM inference

## Quick Start

```bash
# Create venv
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Install deps
pip install -r requirements.txt

# Setup env
cp .env.example .env
# Edit .env with your Groq API key

# Run API
uvicorn app.main:app --reload --port 8000

# Run UI (separate terminal)
streamlit run ui/streamlit_app.py
```

## Project Structure

```
resume-parser/
├── app/
│   ├── main.py           # FastAPI routes
│   ├── models.py         # Pydantic schemas
│   ├── services/
│   │   ├── parser.py     # PDF/DOCX extraction
│   │   └── llm_service.py # Groq integration
│   └── utils/
│       └── logger.py     # Logging config
├── ui/
│   └── streamlit_app.py  # Web interface
├── data/
│   ├── uploads/          # Uploaded files
│   └── storage/          # Parsed results
├── requirements.txt
├── .env.example
└── README.md
```

## API Endpoints

### POST /api/upload

Upload and parse a resume.

```bash
curl -X POST "http://localhost:8000/api/upload" \
  -F "file=@resume.pdf"
```

Response:
```json
{
  "document_id": "abc123",
  "filename": "resume.pdf",
  "data": {
    "contact_info": {...},
    "work_experience": [...],
    "education": [...],
    "skills": [...]
  }
}
```

### GET /api/resume/{document_id}

Get previously parsed resume.

```bash
curl "http://localhost:8000/api/resume/abc123"
```

### GET /api/resumes

List all parsed resumes.

```bash
curl "http://localhost:8000/api/resumes"
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key | Required |
| `GROQ_MODEL` | Model to use | llama-3.3-70b-versatile |
| `API_BASE_URL` | API URL for UI | http://localhost:8000 |

Get your Groq API key at: https://console.groq.com

## Tech Stack

- FastAPI - Backend API
- Streamlit - Frontend UI
- Groq - LLM inference
- PyMuPDF - PDF parsing
- python-docx - DOCX parsing
- Pydantic - Data validation
- Loguru - Logging
