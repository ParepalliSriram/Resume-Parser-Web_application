import io
import re
from collections import Counter

import PyPDF2
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
app.mount('/static', StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory='templates')

STOPWORDS = {
    'a', 'an', 'and', 'as', 'at', 'be', 'by', 'for', 'from', 'has', 'have', 'in', 'is', 'it', 'its',
    'of', 'on', 'or', 'that', 'the', 'to', 'with', 'your', 'you', 'this', 'these', 'those', 'we',
    'our', 'but', 'not', 'more', 'can', 'will', 'should', 'may', 'such', 'include', 'including',
    'their', 'they', 'them', 'which', 'who', 'whom', 'been', 'was', 'were', 'during', 'while',
    'about', 'after', 'before', 'between', 'within', 'through', 'than', 'also', 'each', 'both', 'any',
    'other', 'same', 'many', 'most', 'some', 'all', 'few', 'none', 'even', 'still', 'just', 'yet',
    'ever', 'never', 'often', 'usually', 'always', 'mostly', 'may', 'might', 'must'
} 

GENERIC_JD_TERMS = {
    'responsible', 'responsibilities', 'responsibility', 'strong', 'strongly', 'excellent', 'collaborate',
    'collaborates', 'collaborating', 'team', 'teams', 'work', 'works', 'working', 'will', 'would', 'should',
    'could', 'ability', 'able', 'provide', 'provided', 'support', 'supports', 'supporting', 'requirements',
    'required', 'requirement', 'job', 'jobs', 'years', 'year', 'experience', 'experienced', 'skill', 'skills',
    'develop', 'developed', 'developing', 'manage', 'managed', 'managing', 'lead', 'leads', 'leading',
    'business', 'client', 'clients', 'project', 'projects', 'candidate', 'candidates', 'deliver',
    'delivering', 'delivery', 'perform', 'performed', 'performance', 'process', 'processes', 'help',
    'helps', 'helping', 'use', 'using', 'ensure', 'ensuring', 'related', 'require', 'provides',
    'planning', 'day', 'days', 'within', 'throughout', 'partner', 'partners', 'build', 'building',
    'maintain', 'maintaining', 'align', 'aligned', 'provide', 'providing', 'looking', 'comfortable',
    'comfortable', 'desired', 'seeking', 'remote', 'onsite', 'hybrid', 'excellent', 'highly', 'strong',
    'fast', 'proactive', 'self-motivated', 'self', 'motivated'
}

TOKEN_SYNONYMS = {
    'js': 'javascript',
    'node': 'nodejs',
    'vuejs': 'vue',
    'reactjs': 'react',
    'py': 'python',
    'postgres': 'postgresql',
    'psql': 'postgresql',
    'data-science': 'datascience',
    'machine-learning': 'machinelearning',
    'nlp': 'nlp',
    'csharp': 'csharp',
    'dotnet': 'dotnet',
    'aws': 'aws',
    'gcp': 'gcp',
    'k8s': 'kubernetes',
    'rest': 'rest',
    'apis': 'apis'
}

COMMON_PHRASES = {
    'project management',
    'machine learning',
    'data science',
    'deep learning',
    'user experience',
    'user interface',
    'front end',
    'back end',
    'cloud computing',
    'software engineering',
    'quality assurance',
    'natural language processing',
    'business intelligence',
    'resume parsing',
    'product management',
}


def apply_phrase_replacements(text: str) -> str:
    if not text:
        return ''
    normalized = text.lower()
    for phrase in COMMON_PHRASES:
        normalized = normalized.replace(phrase, phrase.replace(' ', '-'))
    return normalized


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
    text = ''
    for page in reader.pages:
        text += page.extract_text() or ''
    return text


def normalize_token(token: str) -> str:
    token = token.lower().strip(' .,;:()[]{}"\'\n\t')
    token = token.replace('.net', 'dotnet')
    token = token.replace('c++', 'cpp')
    token = token.replace('c#', 'csharp')
    token = TOKEN_SYNONYMS.get(token, token)
    return re.sub(r'[^a-z0-9+\#\.-]', '', token)


def tokenize_text(text: str) -> list[str]:
    raw_tokens = re.findall(r"\b[\w\+\#\.\-]+\b", apply_phrase_replacements(text) or '')
    tokens = []
    for token in raw_tokens:
        normalized = normalize_token(token)
        if not normalized or normalized.isdigit() or normalized in STOPWORDS:
            continue
        tokens.append(normalized)
    return tokens


def parse_resume(text: str) -> Counter:
    return Counter(tokenize_text(text))


def get_keyword_set(value, for_job: bool = False) -> set[str]:
    if isinstance(value, Counter):
        tokens = list(value.elements())
    elif isinstance(value, str):
        tokens = tokenize_text(value)
    elif isinstance(value, (list, set, tuple)):
        tokens = [normalize_token(str(v)) for v in value if isinstance(v, str) and v.strip()]
    else:
        tokens = []

    if for_job:
        tokens = [token for token in tokens if token and token not in GENERIC_JD_TERMS]
    return set(token for token in tokens if token and token not in STOPWORDS)


def compute_alignment(resume_text_or_tokens, job_text_or_tokens) -> dict:
    resume_terms = get_keyword_set(resume_text_or_tokens)
    job_terms = get_keyword_set(job_text_or_tokens, for_job=True)
    if not job_terms:
        job_terms = get_keyword_set(job_text_or_tokens, for_job=False)

    matched_keywords = sorted(resume_terms & job_terms)
    missing_keywords = sorted(job_terms - resume_terms)
    match_score = int(round(100 * len(matched_keywords) / max(len(job_terms), 1)))
    if match_score > 100:
        match_score = 100

    recommendations = []
    if matched_keywords:
        recommendations.append('Keywords matched: ' + ', '.join(matched_keywords[:12]) + '.')
    if missing_keywords:
        recommendations.append('Add or highlight these keywords: ' + ', '.join(missing_keywords[:12]) + '.')
    if not matched_keywords:
        recommendations.append('No job-specific keywords were found in the resume. Include top required skills from the job description.')

    return {
        'match_score': match_score,
        'matched_keywords': matched_keywords,
        'missing_keywords': missing_keywords,
        'recommendations': recommendations,
    }


def score_resume(parsed_data: Counter, full_text: str = '') -> tuple[int, list[str]]:
    parsed_words = get_keyword_set(parsed_data)
    vote = 20
    improvements: list[str] = []

    categories = [
        ('programming languages', ['python', 'java', 'c', 'cpp', 'csharp', 'javascript', 'typescript', 'ruby', 'sql', 'dotnet', 'go', 'rust']),
        ('frameworks', ['react', 'reactjs', 'angular', 'vue', 'spring', 'springboot', 'flask', 'django', 'express', 'nodejs']),
        ('cloud', ['aws', 'azure', 'gcp', 'docker', 'kubernetes']),
        ('databases', ['mysql', 'postgresql', 'mongodb', 'oracle', 'sqlserver', 'sqlite']),
        ('platforms', ['linux', 'windows', 'macos', 'android', 'ios']),
    ]

    for label, keywords in categories:
        found = [keyword for keyword in keywords if keyword in parsed_words]
        if found:
            vote += min(len(found), 3) * 10
        else:
            example_terms = ', '.join(keywords[:3])
            improvements.append(f'Include stronger {label} keywords where relevant, such as {example_terms}.')

    experience_keywords = {'experience', 'project', 'internship', 'developed', 'managed', 'implemented', 'worked', 'lead', 'designed', 'created', 'delivered', 'achieved'}
    if parsed_words & experience_keywords:
        vote += 15
    else:
        improvements.append('Describe your work experience and deliverables more clearly.')

    if len(full_text or '') < 360:
        improvements.append('Make your resume more detailed with specific accomplishments and measurable results.')

    return max(0, min(vote, 100)), improvements


@app.get('/', response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse('index.html', {'request': request})


@app.get('/about', response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse('about.html', {'request': request})


@app.get('/contact', response_class=HTMLResponse)
async def contact(request: Request):
    return templates.TemplateResponse('contact.html', {'request': request})


@app.post('/upload')
async def upload_file(resume: UploadFile = File(...), job_description: str = Form('')):
    if not resume.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail='Invalid file type. Only PDF is supported.')

    data = await resume.read()
    if not data:
        raise HTTPException(status_code=400, detail='Uploaded file is empty.')

    text = extract_text_from_pdf(data)
    parsed_data = parse_resume(text)
    score, improvements = score_resume(parsed_data, text)

    response = {
        'baseline_score': score,
        'baseline_improvements': improvements,
        'resume_text': text,
    }

    if job_description.strip():
        response.update(compute_alignment(text, job_description))

    return JSONResponse(response)


@app.post('/evaluate')
async def evaluate_resume(payload: dict):
    resume_text = payload.get('resume_text', '')
    job_description = payload.get('job_description') or payload.get('requirements', '')

    if not isinstance(resume_text, str) or not resume_text.strip():
        raise HTTPException(status_code=400, detail='resume_text is required.')
    if not isinstance(job_description, str) or not job_description.strip():
        raise HTTPException(status_code=400, detail='job_description or requirements is required.')

    return JSONResponse(compute_alignment(resume_text, job_description))


if __name__ == '__main__':
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
