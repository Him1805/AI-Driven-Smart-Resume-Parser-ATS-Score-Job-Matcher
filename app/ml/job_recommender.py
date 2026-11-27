"""
Job Recommendation Engine.
Matches candidate profile against demo job listings and ranks them by compatibility.
Listings are clearly marked as demonstration data.
"""
import re
import logging
from app.ml.skill_data import DEMO_JOBS, JOB_ROLE_SKILLS

logger = logging.getLogger(__name__)


def recommend_jobs(parsed_resume: dict) -> dict:
    """
    Returns categorised job recommendations with compatibility scores.
    All listings are demonstration data unless sourced from an external API.
    """
    candidate_skills = _get_skills(parsed_resume)
    candidate_years = parsed_resume.get("total_experience_years") or 0.0
    highest_edu = (parsed_resume.get("highest_degree") or "").lower()

    recommendations = []

    for job in DEMO_JOBS:
        required = set(s.lower() for s in job.get("required_skills", []))
        matched = candidate_skills & required
        missing = required - candidate_skills
        partial = _find_partials(candidate_skills, missing)
        partial_names = {p["missing"] for p in partial}
        actual_missing = [s for s in missing if s not in partial_names]

        # Skill overlap score (60% of total)
        if required:
            skill_ratio = len(matched) / len(required)
        else:
            skill_ratio = 0.5
        skill_score = skill_ratio * 60

        # Experience score (25% of total)
        exp_score = _experience_score(candidate_years, job.get("experience", "0")) * 25

        # Education score (15% of total)
        edu_score = _education_score(highest_edu) * 15

        total_score = round(min(skill_score + exp_score + edu_score, 100), 1)

        # Categorise
        if total_score >= 80:
            category = "high"
            category_label = "Highly Suitable"
        elif total_score >= 60:
            category = "moderate"
            category_label = "Moderately Suitable"
        else:
            category = "skill_dev"
            category_label = "Skill Development Required"

        recommendations.append({
            "job_title": job["title"],
            "company_name": job["company"],
            "location": job["location"],
            "salary_range": job.get("salary_range", "Not specified"),
            "experience_required": job.get("experience", "Not specified"),
            "required_skills": sorted(required),
            "matched_skills": sorted(matched),
            "missing_skills": sorted(actual_missing),
            "partial_skills": partial,
            "compatibility_score": total_score,
            "category": category,
            "category_label": category_label,
            "application_link": job.get("link", "#"),
            "source": "demo",
            "disclaimer": "This is a sample/demonstration job listing.",
        })

    # Sort by compatibility
    recommendations.sort(key=lambda x: x["compatibility_score"], reverse=True)

    return {
        "recommendations": recommendations,
        "highly_suitable": [r for r in recommendations if r["category"] == "high"],
        "moderately_suitable": [r for r in recommendations if r["category"] == "moderate"],
        "skill_development": [r for r in recommendations if r["category"] == "skill_dev"],
        "total_count": len(recommendations),
        "disclaimer": (
            "All job listings are demonstration data. "
            "They do not represent real vacancies or guarantee employment. "
            "Use verified job portals for actual applications."
        ),
    }


def generate_career_roadmap(parsed_resume: dict, target_role: str) -> dict:
    """Generate a learning roadmap for the target role."""
    from app.ml.skill_gap_analyzer import analyze_skill_gap
    gap_data = analyze_skill_gap(parsed_resume, target_role)

    role_data = {}
    from app.ml.skill_data import JOB_ROLE_SKILLS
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


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_skills(parsed: dict) -> set:
    skills = set()
    for field in ["technical_skills", "programming_languages", "tools_technologies"]:
        for s in (parsed.get(field) or []):
            skills.add(s.lower())
    return skills


def _experience_score(candidate_years: float, job_experience: str) -> float:
    # Parse job_experience like "1–3 years" or "2-5 years"
    match = re.search(r"(\d+)", str(job_experience))
    if match:
        min_req = int(match.group(1))
        if candidate_years >= min_req:
            return 1.0
        elif candidate_years >= min_req * 0.5:
            return 0.7
        else:
            return 0.3
    return 0.6  # Default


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


def _find_partials(candidate_skills: set, missing: set) -> list:
    partials = []
    for m in missing:
        for cs in candidate_skills:
            if m in cs or cs in m or (len(m) > 4 and len(cs) > 4 and (m[:4] == cs[:4])):
                partials.append({"missing": m, "have": cs})
                break
    return partials


def _suggest_projects(role: str) -> list:
    suggestions = {
        "data analyst": [
            "Sales Dashboard using Power BI / Tableau",
            "Customer Churn Analysis with Python & SQL",
            "COVID-19 Data Visualization Project",
            "E-commerce Revenue Analysis Report",
        ],
        "data scientist": [
            "Sentiment Analysis on Twitter Data",
            "House Price Prediction using ML",
            "Customer Segmentation with K-Means",
            "End-to-end ML Pipeline with MLflow",
        ],
        "machine learning engineer": [
            "Image Classification with CNN (TensorFlow)",
            "NLP Text Classifier deployed as REST API",
            "Recommendation System (collaborative filtering)",
            "Real-time model serving with FastAPI + Docker",
        ],
        "web developer": [
            "Full-stack e-commerce application",
            "Real-time chat application (WebSockets)",
            "RESTful API with authentication (JWT)",
            "Progressive Web App (PWA)",
        ],
        "python developer": [
            "Django REST API with JWT Authentication",
            "Automated Web Scraper with Selenium",
            "CLI Task Manager with SQLite",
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
