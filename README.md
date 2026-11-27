# AI-Driven Smart Resume Parser, ATS Score & Job Matcher

> MCA Final-Year Major Project — Full-Stack AI-powered career platform

---

## Project Overview

**SmartResume AI** is a complete, production-quality web application that:

1. Parses resumes (PDF, DOCX, DOC, TXT, RTF) using NLP to extract structured information.
2. Calculates an **ATS compatibility score** across 7 weighted categories.
3. Matches your resume against a **job description** using semantic similarity (Sentence Transformers).
4. Performs a detailed **skill gap analysis** for any target job role.
5. Generates a **week-by-week learning roadmap** tailored to your skills.
6. Provides **AI-based job recommendations** ranked by compatibility.
7. Gives **personalised improvement suggestions** and allows downloading an improved resume in PDF or DOCX.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Flask 3.0 |
| Database | SQLite (default) / MySQL |
| NLP | spaCy (en_core_web_sm), NLTK |
| AI/ML | Sentence Transformers (all-MiniLM-L6-v2), Scikit-learn |
| Resume Parsing | pdfplumber, PyMuPDF, python-docx, striprtf |
| PDF/DOCX Generation | ReportLab, python-docx |
| Frontend | Bootstrap 5.3, Chart.js 4, Bootstrap Icons |
| Auth | Flask-Login, Flask-Bcrypt |

---

## Project Structure

```
smart-resume-parser/
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── models/                  # SQLAlchemy models
│   │   ├── user.py
│   │   ├── resume.py
│   │   ├── analysis.py
│   │   └── jobs.py
│   ├── routes/                  # Flask blueprints
│   │   ├── auth.py              # Register, login, profile
│   │   ├── main.py              # Dashboard, history
│   │   ├── resume.py            # Upload, view, edit, download
│   │   ├── analysis.py          # ATS, job match, skill gap, improve
│   │   ├── jobs.py              # Recommendations, roadmap
│   │   └── api.py               # JSON API endpoints
│   ├── ml/                      # AI/ML modules
│   │   ├── resume_parser.py     # NLP resume parser
│   │   ├── ats_scorer.py        # ATS scoring engine
│   │   ├── job_matcher.py       # JD matching with semantic similarity
│   │   ├── skill_gap_analyzer.py# Skill gap analysis
│   │   ├── job_recommender.py   # Job recommendation engine
│   │   └── skill_data.py        # Skills KB & job role data
│   ├── utils/
│   │   ├── file_handler.py      # Secure upload & text extraction
│   │   ├── pdf_generator.py     # Resume PDF/DOCX generation
│   │   └── validators.py        # Input validators
│   ├── templates/               # Jinja2 HTML templates
│   └── static/                  # CSS, JS, images
├── instance/                    # SQLite database (auto-created)
├── uploads/                     # Uploaded resume files
├── config.py                    # Configuration
├── run.py                       # Entry point
├── setup.py                     # Dependency & model download script
├── requirements.txt
├── .env.example
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.10 or higher
- pip

### Step 1 — Clone or download the project

```bash
cd "Project AI-Driven Smart Resume Parser"
```

### Step 2 — Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### Step 3 — Run the setup script (recommended)

This installs all dependencies, downloads the spaCy model, NLTK data, and the Sentence Transformer model.

```bash
python setup.py
```

If you prefer manual installation:

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Step 4 — Configure environment (optional)

```bash
cp .env.example .env
# Edit .env with your values
```

### Step 5 — Run the application

```bash
python run.py
```

Open your browser at: **http://localhost:5000**

---

## First Run Workflow

1. Navigate to `http://localhost:5000`
2. Click **Get Started Free** → Register an account
3. Login and go to the **Dashboard**
4. Click **Upload Resume** → drag and drop or browse for your PDF/DOCX
5. The AI automatically parses your resume and displays extracted information
6. Click **Edit** to correct any extraction errors
7. Click **Get ATS Score** to see your compatibility score
8. Use **Job Description Matching** to compare your resume to a specific job
9. Run **Skill Gap Analysis** for your target role
10. View your **Career Roadmap** with a week-by-week learning plan
11. Check **Job Recommendations** to see matching roles
12. Download your improved resume as PDF or DOCX

---

## Database Schema

| Table | Purpose |
|---|---|
| `users` | User accounts and profiles |
| `resumes` | Uploaded resume files |
| `extracted_resume_data` | NLP-extracted resume fields |
| `ats_analysis` | ATS scores and category breakdowns |
| `job_descriptions` | Pasted/uploaded job descriptions |
| `skill_analysis` | Skill gap analysis results |
| `recommended_jobs` | Job recommendations per resume |
| `career_roadmaps` | Learning roadmaps per role |
| `analysis_history` | Audit trail of all analyses |

---

## ATS Score Weights

| Category | Weight |
|---|---|
| Skills Relevance | 30% |
| Educational Qualification | 15% |
| Work Experience | 15% |
| Keyword Optimisation | 15% |
| Resume Formatting | 10% |
| Projects & Certifications | 10% |
| Contact Information | 5% |

> **Disclaimer:** The ATS score is an estimated compatibility score based on the resume content and selected job description. It does not represent an actual score from any company's ATS software.

---

## Supported File Formats

| Format | Parser Used |
|---|---|
| `.pdf` | pdfplumber → PyMuPDF (fallback) |
| `.docx` | python-docx |
| `.doc` | python-docx → antiword → unoconv (fallback chain) |
| `.txt` | chardet + native read |
| `.rtf` | striprtf |

---

## Security Features

- Passwords hashed with bcrypt (10 rounds)
- CSRF protection on all forms (Flask-WTF)
- File type validation (extension + MIME check)
- 10 MB file size limit
- Uploaded files stored with UUID names, not original names
- User-scoped data access (users can only access their own resumes)
- Resume soft-delete with physical file removal

---

## Optional MySQL Configuration

Install PyMySQL:
```bash
pip install pymysql
```

Set `DATABASE_URL` in `.env`:
```
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/smart_resume_db
```

Create the MySQL database first:
```sql
CREATE DATABASE smart_resume_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## Notes on DOC File Support

Legacy `.doc` files use a proprietary Microsoft binary format. The application attempts three conversion approaches in order:
1. python-docx (works with some .doc files)
2. `antiword` command-line tool (install separately on Linux: `sudo apt install antiword`)
3. `unoconv` (requires LibreOffice: `sudo apt install unoconv`)

For best results, convert `.doc` files to `.docx` or `.pdf` before uploading.

---

## Offline / Local AI Operation

All AI features work **completely offline** after initial model download:
- spaCy `en_core_web_sm` — NER for name extraction
- Sentence Transformers `all-MiniLM-L6-v2` — semantic similarity
- scikit-learn — cosine similarity computation

No external API calls are made during analysis. The OpenAI API key is optional and not required for any core functionality.

---

## Licence

This project is developed as an MCA Final Year academic project.
