"""
Skill Gap Analyser.
Compares candidate skills with target-role requirements and classifies gaps.
"""
import re
import logging
from app.ml.skill_data import JOB_ROLE_SKILLS, LEARNING_ROADMAPS, GENERIC_ROADMAP

logger = logging.getLogger(__name__)


def analyze_skill_gap(parsed_resume: dict, target_role: str) -> dict:
    """
    Returns a complete skill gap report for the given target role.
    """
    target_role_lower = target_role.lower().strip()

    # Find the closest role in our knowledge base
    role_data = _find_role_data(target_role_lower)
    if not role_data:
        return _generic_analysis(parsed_resume, target_role)

    essential = set(s.lower() for s in role_data.get("essential", []))
    recommended = set(s.lower() for s in role_data.get("recommended", []))
    all_required = essential | recommended

    # Candidate skills
    candidate_skills = _get_candidate_skills(parsed_resume)

    # Classification
    present = []
    missing_essential = []
    missing_recommended = []
    partial = []

    for skill in sorted(essential):
        if skill in candidate_skills:
            present.append({"skill": skill, "category": "essential", "status": "present"})
        else:
            # Check partial matches
            partial_match = _find_partial(skill, candidate_skills)
            if partial_match:
                partial.append({
                    "required": skill,
                    "have": partial_match,
                    "category": "essential",
                })
            else:
                missing_essential.append(skill)

    for skill in sorted(recommended):
        if skill in candidate_skills:
            present.append({"skill": skill, "category": "recommended", "status": "present"})
        elif skill not in {p["required"] for p in partial}:
            partial_match = _find_partial(skill, candidate_skills)
            if partial_match:
                partial.append({
                    "required": skill,
                    "have": partial_match,
                    "category": "recommended",
                })
            else:
                missing_recommended.append(skill)

    all_missing = missing_essential + missing_recommended

    # Gap percentage (weighted: essential gaps count more)
    total_weight = len(essential) * 2 + len(recommended)
    missing_weight = len(missing_essential) * 2 + len(missing_recommended)
    gap_pct = round(missing_weight / max(total_weight, 1) * 100, 1)

    # Proficiency estimation (heuristic)
    proficiency = _estimate_proficiency(parsed_resume)

    # Career roadmap
    roadmap = _get_roadmap(target_role_lower, candidate_skills, missing_essential)

    return {
        "target_role": target_role,
        "matched_role_key": target_role_lower,
        "present_skills": present,
        "missing_essential": missing_essential,
        "missing_recommended": missing_recommended,
        "all_missing": all_missing,
        "partial_skills": partial,
        "gap_percentage": gap_pct,
        "readiness_score": round(100 - gap_pct, 1),
        "skill_proficiency": proficiency,
        "essential_skills": sorted(essential),
        "recommended_skills": sorted(recommended),
        "emerging_technologies": role_data.get("emerging", []),
        "tools": role_data.get("tools", []),
        "certifications": role_data.get("certifications", []),
        "salary_range": role_data.get("salary_range", "Not available"),
        "experience_years": role_data.get("experience_years", "0-3"),
        "roadmap": roadmap,
    }


# ── Role matching ─────────────────────────────────────────────────────────────

def _find_role_data(role: str) -> dict:
    """Find best matching role in JOB_ROLE_SKILLS dict."""
    # Exact match
    if role in JOB_ROLE_SKILLS:
        return JOB_ROLE_SKILLS[role]

    # Partial match
    for key in JOB_ROLE_SKILLS:
        if key in role or role in key:
            return JOB_ROLE_SKILLS[key]

    # Keyword matching
    keywords = role.split()
    for key in JOB_ROLE_SKILLS:
        for kw in keywords:
            if len(kw) > 3 and kw in key:
                return JOB_ROLE_SKILLS[key]

    return {}


# ── Candidate skills ──────────────────────────────────────────────────────────

def _get_candidate_skills(parsed: dict) -> set:
    skills = set()
    for field in ["technical_skills", "programming_languages", "tools_technologies", "soft_skills"]:
        for s in (parsed.get(field) or []):
            skills.add(s.lower())
    return skills


# ── Partial match helper ──────────────────────────────────────────────────────

RELATED = {
    "sql": ["mysql", "postgresql", "sqlite", "oracle"],
    "python": ["python 3", "python scripting"],
    "machine learning": ["ml", "scikit-learn"],
    "deep learning": ["neural networks", "tensorflow", "pytorch"],
    "data visualization": ["matplotlib", "seaborn", "plotly", "power bi", "tableau"],
    "statistics": ["statistical analysis"],
    "advanced sql": ["sql", "mysql", "postgresql"],
    "rest api": ["api", "restful", "fastapi"],
    "cloud platforms": ["aws", "azure", "gcp"],
}


def _find_partial(required: str, candidate_skills: set) -> str:
    # First check the explicit curated related-skills map — this is always safe
    if required in RELATED:
        for variant in RELATED[required]:
            if variant in candidate_skills:
                return variant

    # Word-boundary substring check only for tokens long enough (≥5 chars)
    # Prevents "c" matching "css"/"mvc"/"gcp", "sql" matching "postgresql" etc.
    if len(required) >= 5:
        for skill in candidate_skills:
            if len(skill) >= 5:
                if re.search(r"\b" + re.escape(required) + r"\b", skill):
                    return skill
                if re.search(r"\b" + re.escape(skill) + r"\b", required):
                    return skill

    return ""


# ── Proficiency estimation ────────────────────────────────────────────────────

def _estimate_proficiency(parsed: dict) -> dict:
    """
    Heuristic proficiency levels based on:
    - Presence in certifications (Advanced)
    - Presence in work experience with years (Intermediate/Advanced)
    - Mentioned in projects only (Beginner/Intermediate)
    - Mentioned in skills only (Beginner)
    """
    proficiency = {}

    # Build text corpus for context
    exp_text = " ".join(
        (e.get("description") or "") + " " + (e.get("title") or "")
        for e in (parsed.get("work_experience") or [])
    ).lower()

    proj_text = " ".join(
        (p.get("description") or "") + " " + (p.get("name") or "")
        for p in (parsed.get("projects") or [])
    ).lower()

    cert_text = " ".join(
        (c.get("name") if isinstance(c, dict) else str(c))
        for c in (parsed.get("certifications") or [])
    ).lower()

    total_years = parsed.get("total_experience_years") or 0

    all_skills = set(
        s.lower()
        for field in ["technical_skills", "programming_languages", "tools_technologies"]
        for s in (parsed.get(field) or [])
    )

    for skill in all_skills:
        in_certs = skill in cert_text
        in_exp = skill in exp_text
        in_proj = skill in proj_text

        if in_certs and total_years >= 2:
            level = "Advanced"
        elif in_exp and total_years >= 2:
            level = "Intermediate"
        elif in_exp or (in_proj and total_years >= 1):
            level = "Intermediate"
        elif in_proj:
            level = "Beginner"
        else:
            level = "Beginner"

        proficiency[skill] = level

    return proficiency


# ── Learning roadmap ──────────────────────────────────────────────────────────

def _get_roadmap(role: str, candidate_skills: set, missing_essential: list) -> list:
    # Get base roadmap
    roadmap_template = LEARNING_ROADMAPS.get(role, [])

    if not roadmap_template:
        # Try partial match
        for key in LEARNING_ROADMAPS:
            if key in role or role in key:
                roadmap_template = LEARNING_ROADMAPS[key]
                break

    if not roadmap_template:
        roadmap_template = GENERIC_ROADMAP

    # Filter out items the candidate already knows
    filtered = []
    for item in roadmap_template:
        topic_lower = item.get("topic", "").lower()
        already_known = any(
            skill in topic_lower or topic_lower in skill
            for skill in candidate_skills
        )
        entry = dict(item)
        entry["already_known"] = already_known
        entry["priority"] = "high" if any(m in topic_lower for m in missing_essential) else "normal"
        filtered.append(entry)

    return filtered


# ── Generic fallback ──────────────────────────────────────────────────────────

def _generic_analysis(parsed: dict, target_role: str) -> dict:
    candidate_skills = _get_candidate_skills(parsed)
    return {
        "target_role": target_role,
        "matched_role_key": None,
        "present_skills": [{"skill": s, "category": "general", "status": "present"} for s in sorted(candidate_skills)],
        "missing_essential": [],
        "missing_recommended": [],
        "all_missing": [],
        "partial_skills": [],
        "gap_percentage": 0.0,
        "readiness_score": 60.0,
        "skill_proficiency": _estimate_proficiency(parsed),
        "essential_skills": [],
        "recommended_skills": [],
        "emerging_technologies": [],
        "tools": [],
        "certifications": [],
        "salary_range": "Not available",
        "experience_years": "0-3",
        "roadmap": GENERIC_ROADMAP,
        "note": f"No specific role data found for '{target_role}'. Showing general skills analysis.",
    }
