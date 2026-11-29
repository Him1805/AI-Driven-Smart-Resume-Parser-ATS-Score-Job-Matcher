"""
Job Recommendation Engine — Live Version
Fetches real jobs from JSearch API (LinkedIn, Indeed, Glassdoor, Google Jobs)
and scores them against the candidate's parsed resume.
Falls back to demo data if API is unavailable.
"""
import re
import logging
from app.ml.job_fetcher import fetch_jobs, normalize_job
from app.ml.skill_data import DEMO_JOBS, JOB_ROLE_SKILLS

logger = logging.getLogger(__name__)


def recommend_jobs(parsed_resume: dict) -> dict:
    """
    Returns categorised real job recommendations with compatibility scores.
    Fetches live jobs from JSearch API based on resume skills and role.
    Falls back to demo data if API unavailable.
    """
    candidate_skills = _get_skills(parsed_resume)
    candidate_years = parsed_resume.get("total_experience_years") or 0.0
    highest_edu = (parsed_resume.get("highest_degree") or "").lower()

    # Build search queries from resume
    search_queries = _build_search_queries(parsed_resume)
    logger.info("Job search queries: %s", search_queries)

    # Fetch live jobs
    raw_jobs = []
    for query in search_queries[:3]:  # Max 3 queries to save API quota
        jobs = fetch_jobs(
            query=query,
            location="India",
            num_pages=2,
            date_posted="month",
        )
        raw_jobs.extend(jobs)

    # Also fetch remote jobs
    if search_queries:
        remote_jobs = fetch_jobs(
            query=search_queries[0],
            location="India",
            num_pages=1,
            date_posted="month",
            remote_jobs_only=True,
        )
        raw_jobs.extend(remote_jobs)

    use_demo = False
    if not raw_jobs:
        logger.warning("JSearch API returned no jobs — falling back to demo data.")
        use_demo = True
        return _demo_fallback(parsed_resume, candidate_skills, candidate_years, highest_edu)

    # Normalize all jobs
    normalized = []
    seen_ids = set()
    for raw in raw_jobs:
        jid = raw.get("job_id", "")
        if jid in seen_ids:
            continue
        seen_ids.add(jid)
        try:
            normalized.append(normalize_job(raw))
        except Exception as e:
            logger.warning("Failed to normalize job: %s", e)

    # Score each job
    recommendations = []
    for job in normalized:
        scored = _score_job(job, candidate_skills, candidate_years, highest_edu)
        recommendations.append(scored)

    # Sort by match score descending
    recommendations.sort(key=lambda x: x["compatibility_score"], reverse=True)

    # Take top 30
    recommendations = recommendations[:30]

    # Categorise
    highly = [r for r in recommendations if r["compatibility_score"] >= 80]
    moderate = [r for r in recommendations if 60 <= r["compatibility_score"] < 80]
    skill_dev = [r for r in recommendations if r["compatibility_score"] < 60]

    return {
        "recommendations": recommendations,
        "highly_suitable": highly,
        "moderately_suitable": moderate,
        "skill_development": skill_dev,
        "total_count": len(recommendations),
        "source": "live",
        "disclaimer": (
            f"Showing {len(recommendations)} real jobs fetched live from LinkedIn, Indeed, "
            "Glassdoor and Google Jobs via JSearch API. Apply links go directly to the "
            "original job posting."
        ),
    }


def _score_job(job: dict, candidate_skills: set, candidate_years: float, highest_edu: str) -> dict:
    """Score a normalized job against candidate profile."""
    required_skills = set(s.lower() for s in (job.get("required_skills") or []))

    # Skill match
    if required_skills:
        matched = candidate_skills & required_skills
        missing = required_skills - candidate_skills
        skill_ratio = len(matched) / len(required_skills)
    else:
        # No skills extracted — give neutral score
        matched = set()
        missing = set()
        skill_ratio = 0.5

    skill_score = skill_ratio * 60

    # Experience score (25%)
    exp_text = job.get("experience_required", "")
    exp_score = _experience_score(candidate_years, exp_text) * 25

    # Education score (15%)
    edu_score = _education_score(highest_edu) * 15

    total_score = round(min(skill_score + exp_score + edu_score, 100), 1)

    # Category
    if total_score >= 80:
        category = "high"
        category_label = "Highly Suitable"
    elif total_score >= 60:
        category = "moderate"
        category_label = "Moderately Suitable"
    else:
        category = "skill_dev"
        category_label = "Skill Development Required"

    return {
        **job,
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing),
        "compatibility_score": total_score,
        "category": category,
        "category_label": category_label,
        # Alias for template compatibility
        "job_title": job.get("job_title", ""),
        "company_name": job.get("company_name", ""),
        "location": job.get("location", ""),
        "salary_range": job.get("salary", "Not disclosed"),
        "experience_required": job.get("experience_required", "Not specified"),
        "application_link": job.get("apply_link", "#"),
        "source": job.get("source", "Job Portal"),
        "posted_date": job.get("posted_date", "Recent"),
        "work_mode": job.get("work_mode", "Onsite"),
        "required_skills": sorted(required_skills),
    }


def _build_search_queries(parsed_resume: dict) -> list:
    """Build smart search queries from resume data."""
    queries = []

    # From work experience titles
    for exp in (parsed_resume.get("work_experience") or [])[:2]:
        title = exp.get("title", "")
        if title and len(title) > 3:
            queries.append(title)

    # From top programming languages
    langs = parsed_resume.get("programming_languages") or []
    tech = parsed_resume.get("technical_skills") or []

    if langs:
        top_lang = langs[0]
        queries.append(f"{top_lang} developer")

    # From skill combinations
    if langs and tech:
        queries.append(f"{langs[0]} {tech[0] if tech else ''} engineer".strip())

    # Fallback generic queries
    if not queries:
        if langs:
            queries.append(f"{langs[0]} developer")
        elif tech:
            queries.append(f"{tech[0]} engineer")
        else:
            queries.append("software developer")

    # Remove duplicates while preserving order
    seen = set()
    unique = []
    for q in queries:
        if q.lower() not in seen and q.strip():
            seen.add(q.lower())
            unique.append(q)

    return unique


def generate_career_roadmap(parsed_resume: dict, target_role: str) -> dict:
    """Generate a learning roadmap for the target role."""
    from app.ml.skill_gap_analyzer import analyze_skill_gap
    gap_data = analyze_skill_gap(parsed_resume, target_role)

    role_data = {}
    role_key = target_role.lower().strip()
    for key in JOB_ROLE_SKILLS:
        if key in role_key or role_key in key:
            role_data = JOB_ROLE_SKILLS[key]
            break

    return {
        "target_role": target_role,
        "essential_skills": gap_data.get("essential_skills", []),
        "recommended_skills": gap_data.get("recommended_skills", []),
        "emerging_technologies": gap_data.get("emerging_technologies", []),
        "tools": role_data.get("tools", []),
        "certifications": gap_data.get("certifications", []),
        "projects_to_build": _suggest_projects(target_role),
        "weekly_plan": gap_data.get("roadmap", []),
        "readiness_score": gap_data.get("readiness_score", 50.0),
        "gap_percentage": gap_data.get("gap_percentage", 50.0),
    }


# ── Demo fallback ─────────────────────────────────────────────────────────────

def _demo_fallback(parsed_resume, candidate_skills, candidate_years, highest_edu) -> dict:
    """Use hardcoded DEMO_JOBS when API is unavailable."""
    recommendations = []
    for job in DEMO_JOBS:
        required = set(s.lower() for s in job.get("required_skills", []))
        matched = candidate_skills & required
        missing = required - candidate_skills

        skill_score = (len(matched) / max(len(required), 1)) * 60
        exp_score = _experience_score(candidate_years, job.get("experience", "0")) * 25
        edu_score = _education_score(highest_edu) * 15
        total_score = round(min(skill_score + exp_score + edu_score, 100), 1)

        category = "high" if total_score >= 80 else "moderate" if total_score >= 60 else "skill_dev"

        recommendations.append({
            "job_title": job["title"],
            "company_name": job["company"],
            "location": job["location"],
            "salary_range": job.get("salary_range", "Not specified"),
            "experience_required": job.get("experience", "Not specified"),
            "required_skills": sorted(required),
            "matched_skills": sorted(matched),
            "missing_skills": sorted(missing),
            "compatibility_score": total_score,
            "category": category,
            "category_label": "Highly Suitable" if category == "high" else "Moderately Suitable" if category == "moderate" else "Skill Development Required",
            "application_link": "#demo",
            "source": "Demo",
            "posted_date": "Sample",
            "work_mode": "Not specified",
            "salary": job.get("salary_range", "Not disclosed"),
        })

    recommendations.sort(key=lambda x: x["compatibility_score"], reverse=True)
    return {
        "recommendations": recommendations,
        "highly_suitable": [r for r in recommendations if r["category"] == "high"],
        "moderately_suitable": [r for r in recommendations if r["category"] == "moderate"],
        "skill_development": [r for r in recommendations if r["category"] == "skill_dev"],
        "total_count": len(recommendations),
        "source": "demo",
        "disclaimer": "API unavailable — showing demo listings. These are not real job postings.",
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_skills(parsed: dict) -> set:
    skills = set()
    for field in ["technical_skills", "programming_languages", "tools_technologies"]:
        for s in (parsed.get(field) or []):
            skills.add(s.lower())
    return skills


def _experience_score(candidate_years: float, exp_text: str) -> float:
    match = re.search(r"(\d+)", str(exp_text))
    if match:
        min_req = int(match.group(1))
        if candidate_years >= min_req:
            return 1.0
        elif candidate_years >= min_req * 0.5:
            return 0.7
        else:
            return 0.3
    return 0.6


def _education_score(highest_edu: str) -> float:
    if any(k in highest_edu for k in ["phd", "doctorate"]):
        return 1.0
    if any(k in highest_edu for k in ["m.tech", "mtech", "mca", "mba", "m.sc", "masters"]):
        return 1.0
    if any(k in highest_edu for k in ["b.tech", "btech", "bca", "b.sc", "bsc", "bachelors", "be"]):
        return 0.85
    if "diploma" in highest_edu:
        return 0.65
    if highest_edu:
        return 0.5
    return 0.4


def _suggest_projects(role: str) -> list:
    suggestions = {
        "data analyst": [
            "Sales Dashboard using Power BI / Tableau",
            "Customer Churn Analysis with Python & SQL",
            "COVID-19 Data Visualization Project",
        ],
        "data scientist": [
            "Sentiment Analysis on Twitter Data",
            "House Price Prediction using ML",
            "Customer Segmentation with K-Means",
        ],
        "machine learning engineer": [
            "Image Classification with CNN (TensorFlow)",
            "NLP Text Classifier deployed as REST API",
            "Real-time model serving with FastAPI + Docker",
        ],
        "web developer": [
            "Full-stack e-commerce application",
            "Real-time chat application (WebSockets)",
            "RESTful API with authentication (JWT)",
        ],
        "python developer": [
            "Django REST API with JWT Authentication",
            "Automated Web Scraper with Selenium",
            "Flask Microservice with Docker",
        ],
    }
    role_lower = role.lower()
    for key in suggestions:
        if key in role_lower or role_lower in key:
            return suggestions[key]
    return [
        "Portfolio project demonstrating core role skills",
        "Open-source contribution to a relevant library",
        "End-to-end application deployment on cloud",
    ]
