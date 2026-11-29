"""
Live Job Fetcher — Multi-source
Primary:  Remotive API  (free, no key, remote tech jobs — works immediately)
Secondary: JSearch API  (via RapidAPI — LinkedIn/Indeed/Glassdoor, requires active subscription)
Results are cached for 1 hour to avoid repeat calls.
"""
import os
import re
import time
import logging
import requests

logger = logging.getLogger(__name__)

# In-memory cache: { key: (timestamp, data) }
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
    Fetch live jobs. Tries JSearch first, falls back to Remotive.
    """
    cache_key = f"{query}|{location}|{remote_jobs_only}"
    cached = _cached(cache_key)
    if cached is not None:
        logger.info("Cache hit: %s", cache_key)
        return cached

    # Try JSearch first
    jsearch_key = _get_jsearch_key()
    if jsearch_key:
        jobs = _fetch_jsearch(query, location, num_pages, date_posted,
                              employment_type, remote_jobs_only, jsearch_key)
        if jobs:
            _store(cache_key, jobs)
            return jobs

    # Fall back to Remotive (free, no key)
    logger.info("Using Remotive API for query: %s", query)
    jobs = _fetch_remotive(query)
    _store(cache_key, jobs)
    return jobs


# ── JSearch (RapidAPI) ────────────────────────────────────────────────────────

def _fetch_jsearch(query, location, num_pages, date_posted,
                   employment_type, remote_jobs_only, api_key) -> list:
    JSEARCH_HOST = "jsearch.p.rapidapi.com"
    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": JSEARCH_HOST,
    }
    all_jobs = []
    for page in range(1, num_pages + 1):
        params = {
            "query": f"{query} in {location}",
            "page": str(page),
            "num_pages": "1",
            "date_posted": date_posted,
        }
        if employment_type:
            params["employment_types"] = employment_type
        if remote_jobs_only:
            params["remote_jobs_only"] = "true"
        try:
            r = requests.get(
                f"https://{JSEARCH_HOST}/search",
                headers=headers, params=params, timeout=12,
            )
            if r.status_code == 200:
                jobs = r.json().get("data", [])
                all_jobs.extend(jobs)
                logger.info("JSearch page %d: %d jobs", page, len(jobs))
            else:
                logger.warning("JSearch returned %d: %s", r.status_code, r.text[:100])
                break
        except Exception as e:
            logger.error("JSearch error: %s", e)
            break

    # Deduplicate
    seen, unique = set(), []
    for j in all_jobs:
        jid = j.get("job_id", "")
        if jid and jid not in seen:
            seen.add(jid)
            unique.append(j)
    return unique


# ── Remotive API (free, no key needed) ───────────────────────────────────────

REMOTIVE_CATEGORIES = {
    "python": "software-dev",
    "javascript": "software-dev",
    "react": "software-dev",
    "node": "software-dev",
    "java": "software-dev",
    "data": "data",
    "machine learning": "data",
    "ml": "data",
    "ai": "data",
    "devops": "devops-sysadmin",
    "cloud": "devops-sysadmin",
    "aws": "devops-sysadmin",
    "design": "design",
    "marketing": "marketing",
    "product": "product",
}


def _fetch_remotive(query: str) -> list:
    query_lower = query.lower()
    category = "software-dev"
    for kw, cat in REMOTIVE_CATEGORIES.items():
        if kw in query_lower:
            category = cat
            break

    cache_key = f"remotive_{category}"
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
            jobs = r.json().get("jobs", [])
            logger.info("Remotive: %d jobs for category '%s'", len(jobs), category)
            normalized = [_normalize_remotive(j) for j in jobs]
            _store(cache_key, normalized)
            return normalized
        else:
            logger.warning("Remotive returned %d", r.status_code)
            return []
    except Exception as e:
        logger.error("Remotive error: %s", e)
        return []


def _normalize_remotive(raw: dict) -> dict:
    tags = raw.get("tags", []) or []
    skills = [t.lower() for t in tags if t][:12]

    salary_str = raw.get("salary", "") or ""
    salary = salary_str.strip() if salary_str.strip() else "Not disclosed"

    desc_html = raw.get("description", "") or ""
    desc_clean = re.sub(r"<[^>]+>", " ", desc_html)
    desc_clean = re.sub(r"\s+", " ", desc_clean).strip()[:500]

    posted = raw.get("publication_date", "") or ""
    posted_date = posted[:10] if posted else "Recent"

    return {
        "job_id": str(raw.get("id", "")),
        "job_title": raw.get("title", "Unknown Role"),
        "company_name": raw.get("company_name", "Unknown Company"),
        "company_logo": raw.get("company_logo", ""),
        "location": raw.get("candidate_required_location", "Worldwide / Remote"),
        "work_mode": "Remote",
        "job_type": (raw.get("job_type", "Full-time") or "Full-time").replace("_", " ").title(),
        "salary": salary,
        "experience_required": _extract_exp(desc_clean),
        "required_skills": skills,
        "job_description": desc_clean,
        "qualifications": [],
        "responsibilities": [],
        "apply_link": raw.get("url", "#"),
        "source": "Remotive",
        "posted_date": posted_date,
        "is_remote": True,
        "employer_website": "",
    }


# ── Normalize JSearch job ─────────────────────────────────────────────────────

def normalize_job(raw: dict) -> dict:
    emp_types = raw.get("job_employment_type", "") or ""
    job_type_map = {"FULLTIME": "Full-time", "PARTTIME": "Part-time",
                    "INTERN": "Internship", "CONTRACTOR": "Contract"}
    job_type = job_type_map.get(emp_types.upper(), emp_types.capitalize() or "Full-time")

    city = raw.get("job_city", "") or ""
    state = raw.get("job_state", "") or ""
    country = raw.get("job_country", "") or ""
    location = ", ".join(p for p in [city, state, country] if p) or "Location not specified"

    is_remote = raw.get("job_is_remote", False)
    work_mode = "Remote" if is_remote else "Onsite"

    min_sal = raw.get("job_min_salary")
    max_sal = raw.get("job_max_salary")
    sal_currency = raw.get("job_salary_currency", "")
    sal_period = raw.get("job_salary_period", "")
    if min_sal and max_sal:
        salary = f"{sal_currency} {int(min_sal):,}–{int(max_sal):,} / {sal_period}"
    elif min_sal:
        salary = f"{sal_currency} {int(min_sal):,}+ / {sal_period}"
    else:
        salary = "Not disclosed"

    highlights = raw.get("job_highlights", {}) or {}
    qualifications = highlights.get("Qualifications", []) or []
    responsibilities = highlights.get("Responsibilities", []) or []
    skills = _extract_skills_from_text(" ".join(qualifications))

    publisher = raw.get("job_publisher", "") or ""
    source_map = {"linkedin": "LinkedIn", "indeed": "Indeed",
                  "glassdoor": "Glassdoor", "google": "Google Jobs",
                  "ziprecruiter": "ZipRecruiter", "dice": "Dice"}
    source = next((v for k, v in source_map.items() if k in publisher.lower()),
                  publisher or "Job Portal")

    posted_at = raw.get("job_posted_at_datetime_utc", "") or ""
    apply_link = raw.get("job_apply_link", "") or raw.get("job_url", "") or "#"

    return {
        "job_id": raw.get("job_id", ""),
        "job_title": raw.get("job_title", "Unknown Role"),
        "company_name": raw.get("employer_name", "Unknown Company"),
        "company_logo": raw.get("employer_logo", ""),
        "location": location,
        "work_mode": work_mode,
        "job_type": job_type,
        "salary": salary,
        "experience_required": _extract_exp(" ".join(qualifications)),
        "required_skills": skills,
        "job_description": (raw.get("job_description", "") or "")[:500],
        "qualifications": qualifications[:5],
        "responsibilities": responsibilities[:5],
        "apply_link": apply_link,
        "source": source,
        "posted_date": posted_at[:10] if posted_at else "Recent",
        "is_remote": is_remote,
        "employer_website": raw.get("employer_website", ""),
    }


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
