"""
Job Description Matcher using semantic similarity (Sentence Transformers) with
skill-overlap fallback when the model is not yet downloaded.
"""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("Sentence transformer loaded.")
        except Exception as e:
            logger.warning("Sentence transformer unavailable: %s. Using keyword fallback.", e)
            _model = False   # Sentinel: "tried and failed"
    return _model if _model else None


def match_resume_to_jd(parsed_resume: dict, jd_text: str, jd_parsed: Optional[dict] = None) -> dict:
    """
    Compare a parsed resume against a job description.
    Returns detailed compatibility report.
    """
    from app.ml.skill_data import TECHNICAL_SKILLS, PROGRAMMING_LANGUAGES

    # --- Extract skills from resume ---
    resume_skills = set(
        s.lower()
        for field in ["technical_skills", "programming_languages", "tools_technologies"]
        for s in (parsed_resume.get(field) or [])
    )

    # --- Extract skills from JD ---
    all_skills = set(TECHNICAL_SKILLS + PROGRAMMING_LANGUAGES)
    jd_lower = jd_text.lower()
    jd_skills = set()
    for skill in all_skills:
        if re.search(r"\b" + re.escape(skill) + r"\b", jd_lower):
            jd_skills.add(skill.lower())

    # Also check explicit requirements from parsed JD if available
    if jd_parsed:
        for s in (jd_parsed.get("required_skills") or []):
            jd_skills.add(s.lower())
        for s in (jd_parsed.get("preferred_skills") or []):
            jd_skills.add(s.lower())

    # --- Skill set comparison ---
    if jd_skills:
        matched_skills = list(resume_skills & jd_skills)
        missing_skills = list(jd_skills - resume_skills)
        partial_skills = _find_partial_matches(resume_skills, missing_skills)
        # Remove items from missing that have a partial match
        partial_names = {p["missing"].lower() for p in partial_skills}
        missing_skills = [s for s in missing_skills if s not in partial_names]
    else:
        matched_skills, missing_skills, partial_skills = [], [], []

    # --- Semantic similarity ---
    semantic_score = _compute_semantic_similarity(parsed_resume, jd_text)

    # --- Skill match ratio ---
    if jd_skills:
        skill_match_ratio = len(matched_skills) / max(len(jd_skills), 1)
    else:
        skill_match_ratio = 0.5  # Neutral if no skills extracted from JD

    # --- Experience match ---
    exp_score = _match_experience(parsed_resume, jd_text)

    # --- Education match ---
    edu_score = _match_education(parsed_resume, jd_text)

    # --- Combined compatibility score ---
    compatibility_score = round(
        (skill_match_ratio * 50)
        + (semantic_score * 25)
        + (exp_score * 15)
        + (edu_score * 10),
        1,
    )
    compatibility_score = min(compatibility_score, 100)

    # --- Recommendations ---
    recommendations = _build_recommendations(
        matched_skills, missing_skills, partial_skills,
        exp_score, edu_score, compatibility_score
    )

    return {
        "compatibility_score": compatibility_score,
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),
        "partial_skills": partial_skills,
        "experience_match": round(exp_score * 100, 1),
        "education_match": round(edu_score * 100, 1),
        "semantic_similarity": round(semantic_score * 100, 1),
        "recommendations": recommendations,
        "jd_required_skills": sorted(jd_skills),
        "total_resume_skills": len(resume_skills),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _compute_semantic_similarity(parsed_resume: dict, jd_text: str) -> float:
    """
    Use sentence-transformers for semantic similarity between resume summary/skills
    and the job description. Falls back to 0.5 if model unavailable.
    """
    model = _get_model()
    if model is None:
        return 0.5  # Neutral fallback

    try:
        import numpy as np
        from sklearn.metrics.pairwise import cosine_similarity

        resume_text = _build_resume_text(parsed_resume)
        if not resume_text.strip():
            return 0.5

        # Chunk JD to avoid exceeding token limits
        jd_chunk = jd_text[:512]
        resume_chunk = resume_text[:512]

        embeddings = model.encode([resume_chunk, jd_chunk])
        sim = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(np.clip(sim, 0, 1))
    except Exception as e:
        logger.warning("Semantic similarity computation failed: %s", e)
        return 0.5


def _build_resume_text(parsed: dict) -> str:
    parts = []
    if parsed.get("professional_summary"):
        parts.append(parsed["professional_summary"])
    for field in ["technical_skills", "programming_languages", "tools_technologies"]:
        parts.extend(parsed.get(field) or [])
    for exp in (parsed.get("work_experience") or []):
        if exp.get("title"):
            parts.append(exp["title"])
        if exp.get("description"):
            parts.append(exp["description"][:200])
    return " ".join(parts)


def _find_partial_matches(resume_skills: set, missing_skills: list) -> list:
    """
    Find cases where a resume skill partially covers a JD requirement.
    Uses the curated RELATED_SKILLS map plus a length-guarded word-boundary
    check — avoids false positives like 'c' matching 'css' or 'sql' matching
    'postgresql'.
    """
    partials = []
    for missing in missing_skills:
        for resume_skill in resume_skills:
            matched = False

            # 1. Check curated related-skills map first (always safe)
            if _are_related(resume_skill, missing):
                matched = True

            # 2. Word-boundary substring check — only for tokens ≥ 5 chars
            elif len(resume_skill) >= 5 and len(missing) >= 5:
                if re.search(r"\b" + re.escape(resume_skill) + r"\b", missing):
                    matched = True
                elif re.search(r"\b" + re.escape(missing) + r"\b", resume_skill):
                    matched = True

            if matched:
                partials.append({
                    "missing": missing,
                    "have": resume_skill,
                    "note": f"You know '{resume_skill}' — consider levelling up to '{missing}'",
                })
                break
    return partials


RELATED_SKILLS = {
    "sql": ["mysql", "postgresql", "sqlite", "oracle", "advanced sql", "tsql"],
    "python": ["python 3", "python programming", "python scripting"],
    "machine learning": ["ml", "scikit-learn", "sklearn"],
    "deep learning": ["neural networks", "tensorflow", "pytorch", "keras"],
    "javascript": ["js", "es6", "ecmascript"],
    "react": ["reactjs", "react.js"],
    "node.js": ["nodejs", "express"],
    "data visualization": ["matplotlib", "seaborn", "plotly", "power bi", "tableau"],
    "statistics": ["statistical analysis", "probability", "regression"],
}


def _are_related(skill_a: str, skill_b: str) -> bool:
    for base, variants in RELATED_SKILLS.items():
        group = {base} | set(variants)
        if skill_a in group and skill_b in group:
            return True
    return False


def _match_experience(parsed: dict, jd_text: str) -> float:
    """Return 0–1 based on how well candidate experience meets JD requirements."""
    candidate_years = parsed.get("total_experience_years") or 0.0

    # Try to extract required years from JD
    year_match = re.search(
        r"(\d+)\+?\s*(?:to\s*(\d+))?\s*years?\s*(?:of\s+)?(?:experience|exp)",
        jd_text, re.IGNORECASE,
    )
    if year_match:
        min_req = int(year_match.group(1))
        max_req = int(year_match.group(2)) if year_match.group(2) else min_req + 2
        if candidate_years >= max_req:
            return 1.0
        elif candidate_years >= min_req:
            return 0.75
        elif candidate_years >= min_req * 0.5:
            return 0.5
        else:
            return 0.25

    # Heuristic when no years mentioned
    if "fresher" in jd_text.lower() or "0-1" in jd_text or "entry level" in jd_text.lower():
        return 1.0 if candidate_years <= 2 else 0.8
    if candidate_years >= 2:
        return 0.8
    elif candidate_years >= 0.5:
        return 0.6
    return 0.4


def _match_education(parsed: dict, jd_text: str) -> float:
    """Return 0–1 based on education match."""
    from app.ml.skill_data import EDUCATION_WEIGHTS

    highest = (parsed.get("highest_degree") or "").lower()
    if not highest:
        return 0.3

    jd_lower = jd_text.lower()

    edu_requirements = {
        "phd": ["phd", "doctorate"],
        "masters": ["m.tech", "mtech", "mca", "mba", "m.sc", "masters", "postgraduate"],
        "bachelors": ["b.tech", "btech", "bca", "b.sc", "bsc", "bachelors", "undergraduate", "degree"],
        "diploma": ["diploma"],
    }

    # Determine candidate level
    candidate_level = "none"
    for level, keys in edu_requirements.items():
        for key in keys:
            if key in highest:
                candidate_level = level
                break

    # Determine required level from JD
    required_level = "bachelors"  # default assumption
    for level, keys in edu_requirements.items():
        for key in keys:
            if key in jd_lower:
                required_level = level
                break

    level_rank = {"none": 0, "diploma": 1, "bachelors": 2, "masters": 3, "phd": 4}
    c_rank = level_rank.get(candidate_level, 0)
    r_rank = level_rank.get(required_level, 2)

    if c_rank >= r_rank:
        return 1.0
    elif c_rank == r_rank - 1:
        return 0.65
    else:
        return 0.3


def _build_recommendations(
    matched, missing, partial, exp_score, edu_score, compat
) -> list:
    recs = []
    if missing:
        top_missing = missing[:5]
        recs.append(
            f"Learn these high-priority missing skills: {', '.join(top_missing)}."
        )
    if partial:
        for p in partial[:3]:
            recs.append(p["note"])
    if exp_score < 0.5:
        recs.append(
            "Your experience may be below the job's requirements. "
            "Highlight relevant projects, internships, and freelance work."
        )
    if edu_score < 0.65:
        recs.append(
            "Your educational qualification may not fully meet the requirements. "
            "Consider supplementing with relevant certifications."
        )
    if compat < 60:
        recs.append(
            "Overall compatibility is below 60%. Focus on building the missing skills "
            "before applying. Consider roles better matched to your current profile."
        )
    elif compat < 80:
        recs.append(
            "Good match. Tailor your resume to highlight the matched skills and "
            "address the missing ones with brief examples or certifications."
        )
    else:
        recs.append(
            "Excellent match! Customise your resume to emphasise relevant experience "
            "and apply with confidence."
        )
    return recs
