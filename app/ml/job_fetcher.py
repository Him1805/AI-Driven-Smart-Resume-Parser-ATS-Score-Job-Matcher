"""
Live Job Fetcher — Multi-source (fully free, no scraping)

Sources:
  1. Remotive API  — free, no key, remote tech jobs (confirmed working)
  2. Jobicy API    — free, no key, remote jobs with skill tags (confirmed working)
  3. JSearch       — salary estimates only (search endpoint removed from free plan)

Results cached 1 hour to avoid repeat calls.
"""
import os
import re
import time
import logging
import requests

logger = logging.getLogger(__name__)

_cache: dict = {}
CACHE_TTL = 3600  # 1 hour


def _cached(key: str):
    if key in _cache:
        ts, data = _cache[key]
        if time.time() - ts < CACHE_TTL:
            return data
    return None


def _store(key: str, data):
    _cache[key] = (time.time(), data)


def _get_jsearch_key() -> str:
    key = os.environ.get("JSEARCH_API_KEY", "")
    if not key:
        try:
            from flask import current_app
            key = current_app.config.get("JSEARCH_API_KEY", "")
        except Exception:
            pass
    return key


# ── Main fetch function ───────────────────────────────────────────────────────

def fetch_jobs(
    query: str,
    location: str = "India",
    num_pages: int = 2,
    date_posted: str = "month",
    employment_type: str = None,
    remote_jobs_only: bool = False,
) -> list:
    """
    Fetch live jobs from Remotive + Jobicy APIs.
    Both are free and require no API key.
    Returns deduplicated list of normalized job dicts.
    """
    cache_key = f"jobs|{query}|{remote_jobs_only}"
    cached = _cached(cache_key)
    if cached is not None:
        logger.info("Cache hit: %s", cache_key)
        return cached

    all_jobs = []

    # Source 1: Remotive
    remotive_jobs = _fetch_remotive(query)
    all_jobs.extend(remotive_jobs)
    logger.info("Remotive: %d jobs", len(remotive_jobs))

    # Source 2: Jobicy
    jobicy_jobs = _fetch_jobicy(query)
    all_jobs.extend(jobicy_jobs)
    logger.info("Jobicy: %d jobs", len(jobicy_jobs))

    # Deduplicate by URL
    seen, unique = set(), []
    for j in all_jobs:
        url = j.get("apply_link", "")
        if url and url not in seen and url != "#":
            seen.add(url)
            unique.append(j)

    logger.info("Total unique live jobs: %d", len(unique))
    _store(cache_key, unique)
    return unique


# ── Remotive API ──────────────────────────────────────────────────────────────

REMOTIVE_CATEGORY_MAP = {
    "python": "software-dev",
    "javascript": "software-dev",
    "typescript": "software-dev",
    "react": "software-dev",
    "node": "software-dev",
    "java": "software-dev",
    "backend": "software-dev",
    "frontend": "software-dev",
    "fullstack": "software-dev",
    "full stack": "software-dev",
    "data": "data",
    "machine learning": "data",
    "ml": "data",
    "ai": "data",
    "analyst": "data",
    "scientist": "data",
    "devops": "devops-sysadmin",
    "cloud": "devops-sysadmin",
    "aws": "devops-sysadmin",
    "linux": "devops-sysadmin",
    "design": "design",
    "ui": "design",
    "ux": "design",
    "product": "product",
    "marketing": "marketing",
}


def _fetch_remotive(query: str) -> list:
    query_lower = query.lower()
    category = "software-dev"
    for kw, cat in REMOTIVE_CATEGORY_MAP.items():
        if kw in query_lower:
            category = cat
            break

    cache_key = f"remotive|{category}"
    cached = _cached(cache_key)
    if cached is not None:
        return cached

    try:
        r = requests.get(
            "https://remotive.com/api/remote-jobs",
            params={"category": category, "limit": 100},
            timeout=12,
        )
        if r.status_code == 200:
            raw_jobs = r.json().get("jobs", [])
            normalized = [_normalize_remotive(j) for j in raw_jobs]
            _store(cache_key, normalized)
            return normalized
        logger.warning("Remotive HTTP %d", r.status_code)
        return []
    except Exception as e:
        logger.error("Remotive error: %s", e)
        return []


def _normalize_remotive(raw: dict) -> dict:
    tags = raw.get("tags", []) or []
    skills = [t.lower() for t in tags if t][:12]

    salary_str = raw.get("salary", "") or ""
    salary = salary_str.strip() or "Not disclosed"

    desc_html = raw.get("description", "") or ""
    desc_clean = re.sub(r"<[^>]+>", " ", desc_html)
    desc_clean = re.sub(r"\s+", " ", desc_clean).strip()[:500]

    posted = (raw.get("publication_date", "") or "")[:10]

    return {
        "job_id": f"remotive_{raw.get('id', '')}",
        "job_title": raw.get("title", "Unknown Role"),
        "company_name": raw.get("company_name", "Unknown Company"),
        "company_logo": raw.get("company_logo", ""),
        "location": raw.get("candidate_required_location", "Worldwide / Remote"),
        "work_mode": "Remote",
        "job_type": (raw.get("job_type") or "Full-time").replace("_", " ").title(),
        "salary": salary,
        "experience_required": _extract_exp(desc_clean),
        "required_skills": skills,
        "job_description": desc_clean,
        "apply_link": raw.get("url", "#"),
        "source": "Remotive",
        "posted_date": posted or "Recent",
        "is_remote": True,
    }


# ── Jobicy API ────────────────────────────────────────────────────────────────

JOBICY_TAG_MAP = {
    "python": "python",
    "javascript": "javascript",
    "react": "react",
    "node": "nodejs",
    "java": "java",
    "data": "data-science",
    "machine learning": "machine-learning",
    "ml": "machine-learning",
    "devops": "devops",
    "cloud": "cloud",
    "aws": "aws",
    "django": "django",
    "flask": "python",
    "typescript": "typescript",
    "golang": "golang",
    "go": "golang",
    "rust": "rust",
    "php": "php",
    "ruby": "ruby",
}

JOBICY_INDUSTRY_MAP = {
    "data": "engineering",
    "machine learning": "engineering",
    "devops": "engineering",
    "cloud": "engineering",
    "design": "design",
    "marketing": "marketing",
    "product": "product",
}


def _fetch_jobicy(query: str) -> list:
    query_lower = query.lower()

    tag = None
    for kw, t in JOBICY_TAG_MAP.items():
        if kw in query_lower:
            tag = t
            break

    industry = "engineering"
    for kw, ind in JOBICY_INDUSTRY_MAP.items():
        if kw in query_lower:
            industry = ind
            break

    cache_key = f"jobicy|{tag}|{industry}"
    cached = _cached(cache_key)
    if cached is not None:
        return cached

    params = {"count": 50, "geo": "worldwide", "industry": industry}
    if tag:
        params["tag"] = tag

    try:
        r = requests.get(
            "https://jobicy.com/api/v2/remote-jobs",
            params=params,
            timeout=12,
        )
        if r.status_code == 200:
            raw_jobs = r.json().get("jobs", [])
            normalized = [_normalize_jobicy(j) for j in raw_jobs]
            _store(cache_key, normalized)
            return normalized
        logger.warning("Jobicy HTTP %d", r.status_code)
        return []
    except Exception as e:
        logger.error("Jobicy error: %s", e)
        return []


def _normalize_jobicy(raw: dict) -> dict:
    tags = raw.get("jobIndustry", []) or []
    extra_tags = raw.get("jobType", []) or []
    all_tags = tags + extra_tags

    # Skills from jobExcerpt text
    excerpt = raw.get("jobExcerpt", "") or ""
    skills = _extract_skills_from_text(excerpt)

    salary_min = raw.get("annualSalaryMin", "")
    salary_max = raw.get("annualSalaryMax", "")
    currency = raw.get("salaryCurrency", "USD")
    if salary_min and salary_max:
        salary = f"{currency} {int(float(salary_min)):,}–{int(float(salary_max)):,} / year"
    elif salary_min:
        salary = f"{currency} {int(float(salary_min)):,}+ / year"
    else:
        salary = "Not disclosed"

    posted = (raw.get("pubDate", "") or "")[:10]
    job_type = ", ".join(raw.get("jobType", [])) if raw.get("jobType") else "Full-time"

    return {
        "job_id": f"jobicy_{raw.get('id', '')}",
        "job_title": raw.get("jobTitle", "Unknown Role"),
        "company_name": raw.get("companyName", "Unknown Company"),
        "company_logo": raw.get("companyLogo", ""),
        "location": raw.get("jobGeo", "Worldwide / Remote"),
        "work_mode": "Remote",
        "job_type": job_type,
        "salary": salary,
        "experience_required": _extract_exp(excerpt),
        "required_skills": skills,
        "job_description": excerpt[:500],
        "apply_link": raw.get("url", "#"),
        "source": "Jobicy",
        "posted_date": posted or "Recent",
        "is_remote": True,
    }


# ── JSearch salary estimate (this endpoint still works) ──────────────────────

def get_salary_estimate(job_title: str, location: str = "India") -> dict:
    """
    Use JSearch /estimated-salary endpoint (still works on free plan).
    Returns salary range for a given job title and location.
    """
    key = _get_jsearch_key()
    if not key:
        return {}

    cache_key = f"salary|{job_title}|{location}"
    cached = _cached(cache_key)
    if cached is not None:
        return cached

    headers = {
        "X-RapidAPI-Key": key,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
    }
    try:
        r = requests.get(
            "https://jsearch.p.rapidapi.com/estimated-salary",
            headers=headers,
            params={"job_title": job_title, "location": location, "radius": "100"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json().get("data", [])
            if data:
                result = {
                    "min_salary": data[0].get("min_salary"),
                    "max_salary": data[0].get("max_salary"),
                    "median_salary": data[0].get("median_salary"),
                    "currency": "USD",
                    "location": data[0].get("location", location),
                }
                _store(cache_key, result)
                return result
    except Exception as e:
        logger.error("JSearch salary estimate error: %s", e)
    return {}


# ── normalize_job (kept for compatibility) ────────────────────────────────────

def normalize_job(raw: dict) -> dict:
    """Passthrough — raw dicts from Remotive/Jobicy are already normalized."""
    return raw


# ── Helpers ───────────────────────────────────────────────────────────────────

SKILL_KEYWORDS = [
    "python", "java", "javascript", "typescript", "react", "angular", "vue",
    "node.js", "django", "flask", "fastapi", "spring", "sql", "mysql",
    "postgresql", "mongodb", "redis", "aws", "azure", "gcp", "docker",
    "kubernetes", "git", "linux", "machine learning", "deep learning",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "excel",
    "power bi", "tableau", "data analysis", "rest api", "graphql",
    "microservices", "ci/cd", "devops", "terraform", "ansible",
    "html", "css", "bootstrap", "tailwind", "php", "ruby", "go", "rust",
    "kotlin", "swift", "flutter", "android", "ios", "c++", "c#", "r",
    "scala", "hadoop", "spark", "kafka", "airflow", "nlp", "computer vision",
]


def _extract_skills_from_text(text: str) -> list:
    text_lower = text.lower()
    found = []
    for skill in SKILL_KEYWORDS:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            found.append(skill)
    return found[:12]


def _extract_exp(text: str) -> str:
    match = re.search(r"(\d+)\+?\s*[-\u2013to]*\s*(\d+)?\s*years?", text, re.IGNORECASE)
    if match:
        low, high = match.group(1), match.group(2)
        return f"{low}\u2013{high} years" if high else f"{low}+ years"
    if re.search(r"fresher|entry.?level|0.?1 year|no experience", text, re.IGNORECASE):
        return "Fresher / Entry Level"
    return "Not specified"
