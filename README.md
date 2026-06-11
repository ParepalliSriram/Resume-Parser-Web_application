# Resume Parser and Job Match Analyzer

A simple FastAPI web app that parses a PDF resume, extracts resume keywords, and compares them with a pasted job description. The app returns a match score, matched keywords, missing keywords, and baseline resume improvement tips.

## Features

- Upload PDF resume and paste job description text
- Extract resume text using `PyPDF2`
- Normalize and tokenize keywords from resume and JD
- Filter generic job terms and compute a job match score
- Baseline resume strength evaluation with recommendations
- Responsive homepage with form, score display, and match recommendations

## Project structure

- `app.py` - FastAPI application, routes, upload handling, resume parsing, matching logic
- `requirements.txt` - Python dependencies
- `templates/`
  - `index.html` - Main interactive resume upload and match page
  - `about.html` - About page
  - `contact.html` - Contact page
- `static/`
  - `style.css` - Application styling
- `venv/` - Local virtual environment (not required to commit)

## Requirements

- Python 3.11+ (or compatible)
- `fastapi`
- `uvicorn[standard]`
- `PyPDF2`
- `python-multipart`

## Setup

1. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Run the app

Start the FastAPI server with Uvicorn:

```powershell
uvicorn app:app --reload
```

Open the browser at:

```text
http://127.0.0.1:8000/
```

## Usage

1. Open the homepage
2. Upload a resume PDF
3. Paste the job description text
4. Click **Analyze now**

The page will display:

- Resume alignment score
- Baseline resume strength
- Job match percentage
- Matched keywords
- Missing keywords
- Improvement recommendations

## API endpoints

- `GET /` - Homepage
- `GET /about` - About page
- `GET /contact` - Contact page
- `POST /upload` - Upload a PDF resume and optional job description
  - Form fields:
    - `resume` (file, PDF)
    - `job_description` (string)
- `POST /evaluate` - Evaluate raw resume text and JD text via JSON payload
  - JSON body:
    - `resume_text` (string)
    - `job_description` or `requirements` (string)

## Notes

- The matching logic normalizes and tokenizes text, applies common phrase replacement, and filters out generic job language.
- The resume parser is built for PDF text extraction and may depend on resume formatting.
- `venv/` is included in this workspace but can be recreated locally with the commands above.
