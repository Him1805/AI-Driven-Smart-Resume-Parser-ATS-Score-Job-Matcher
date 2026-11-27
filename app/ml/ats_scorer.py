"""
ATS Score Calculator.
Evaluates a parsed resume (and optionally a job description) across 7 weighted categories.
Returns detailed scores, strengths, weaknesses, and actionable recommendations.

DISCLAIMER: This is an estimated compatibility score, NOT an actual ATS score
from any company's proprietary HR software.
"""
import re
import math
import logging
from typing import Optional

from app.ml.skill_data import EDUCATION_WEIGHTS, TECHNICAL_SKILLS, PROGRAMMING_LANGUAGES

logger = logging.getLogger(__name__)

# Category weights (must sum to 100)
WEIGHTS = {
    "skills":      30,
    "education":   15,
    "experience":  15,
    "keywords":    15,
    "formatting":  10,
    "projects":    10,
    "contact":      5,
}


def calculate_ats_score(parsed_data: dict, raw_text: str, job_description: Optional[str] = None) -> dict:
    """
    Calculate ATS score. Returns full report dict.
    parsed_data: output from resume_parser.parse_resume()
    raw_text: original resume text
    job_description: optional JD text for keyword alignment
    """
    jd_keywords = _extract_jd_keywords(job_description) if job_description else set()

    # --- Individual category scores (0–100) ---
    skills_score, skills_detail = _score_skills(parsed_data, jd_keywords)
    education_score, education_detail = _score_education(parsed_data)
    experience_score, experience_detail = _score_experience(parsed_data)
    keyword_score, keyword_detail = _score_keywords(parsed_data, raw_text, jd_keywords)
    formatting_score, formatting_detail = _score_formatting(parsed_data, raw_text)
    projects_score, projects_detail = _score_projects(parsed_data)
    contact_score, contact_detail = _score_contact(parsed_data)

    # --- Weighted overall score ---
    overall = (
        skills_score    * WEIGHTS["skills"]    / 100
        + education_score * WEIGHTS["education"] / 100
        + experience_score* WEIGHTS["experience"]/ 100
        + keyword_score   * WEIGHTS["keywords"]  / 100
        + formatting_score* WEIGHTS["formatting"]/ 100
        + projects_score  * WEIGHTS["projects"]  / 100
        + contact_score   * WEIGHTS["contact"]   / 100
    )
    overall = round(min(overall, 100), 1)

    # --- Compile feedback ---
    strengths, weaknesses, recommendations = _compile_feedback(
        skills_detail, education_detail, experience_detail,
        keyword_detail, formatting_detail, projects_detail, contact_detail
    )

    # --- Missing keywords ---
    missing_keywords = list(jd_keywords - _get_resume_keywords(parsed_data)) if jd_keywords else []

    return {
        "overall_score": overall,
        "category_scores": {
            "skills_score": round(skills_score, 1),
            "education_score": round(education_score, 1),
            "experience_score": round(experience_score, 1),
            "keyword_score": round(keyword_score, 1),
            "formatting_score": round(formatting_score, 1),
            "projects_score": round(projects_score, 1),
            "contact_score": round(contact_score, 1),
        },
        "weights": WEIGHTS,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_keywords": missing_keywords[:20],
        "formatting_issues": formatting_detail.get("issues", []),
        "recommendations": recommendations,
        "disclaimer": (
            "This ATS score is an estimated compatibility score based on the "
            "resume content and selected job description. It does not represent "
            "any actual score from a company's ATS software."
        ),
    }


# ── Category scorers ──────────────────────────────────────────────────────────

def _score_skills(parsed: dict, jd_keywords: set) -> tuple:
    tech = parsed.get("technical_skills") or []
    prog = parsed.get("programming_languages") or []
    tools = parsed.get("tools_technologies") or []
    all_skills = set(s.lower() for s in tech + prog + tools)

    total_skills = len(all_skills)
    detail = {}

    if jd_keywords:
        matched = all_skills & jd_keywords
        match_pct = len(matched) / max(len(jd_keywords), 1) * 100
        score = min(match_pct * 1.2, 100)
        detail["matched_jd_skills"] = list(matched)
        detail["total_skills"] = total_skills
        detail["match_rate"] = round(match_pct, 1)
    else:
        # Score based on skill breadth
        if total_skills >= 15:
            score = 90
        elif total_skills >= 10:
            score = 75
        elif total_skills >= 5:
            score = 55
        elif total_skills >= 2:
            score = 35
        else:
            score = 10
        detail["total_skills"] = total_skills

    has_prog = len(prog) > 0
    has_tech = len(tech) > 0
    detail["has_programming_languages"] = has_prog
    detail["has_technical_skills"] = has_tech

    if not has_prog and not has_tech:
        detail["issue"] = "No recognisable technical skills found."
        score = max(score - 20, 0)

    return score, detail


def _score_education(parsed: dict) -> tuple:
    education = parsed.get("education") or []
    highest = parsed.get("highest_degree") or ""
    detail = {"education_entries": len(education), "highest_degree": highest}

    if not education:
        return 20, {**detail, "issue": "No education information detected."}

    # Map to score
    score = 50  # default
    highest_lower = highest.lower()
    for key, weight in sorted(EDUCATION_WEIGHTS.items(), key=lambda x: -x[1]):
        if key in highest_lower:
            score = weight
            break

    # Bonus for GPA
    for edu in education:
        gpa = edu.get("gpa", "")
        if gpa:
            detail["has_gpa"] = True
            score = min(score + 5, 100)
            break

    return min(score, 100), detail


def _score_experience(parsed: dict) -> tuple:
    experiences = parsed.get("work_experience") or []
    years = parsed.get("total_experience_years") or 0.0
    detail = {"experience_count": len(experiences), "total_years": years}

    if not experiences:
        return 20, {**detail, "issue": "No work experience detected."}

    # Score by years
    if years >= 5:
        base = 95
    elif years >= 3:
        base = 80
    elif years >= 1:
        base = 65
    elif years > 0:
        base = 50
    else:
        base = 35  # Has entries but dates unclear

    # Bonus for description quality
    has_descriptions = sum(1 for e in experiences if e.get("description") and len(e["description"]) > 50)
    if has_descriptions >= 2:
        base = min(base + 5, 100)
        detail["has_descriptions"] = True

    return base, detail


def _score_keywords(parsed: dict, raw_text: str, jd_keywords: set) -> tuple:
    resume_kws = _get_resume_keywords(parsed)
    text_lower = raw_text.lower()
    detail = {}

    if jd_keywords:
        matched = resume_kws & jd_keywords
        pct = len(matched) / max(len(jd_keywords), 1) * 100
        score = min(pct * 1.1, 100)
        detail["matched"] = list(matched)
        detail["missing"] = list(jd_keywords - resume_kws)
        detail["match_rate"] = round(pct, 1)
    else:
        # Check for action verbs and power words
        action_verbs = [
            "developed", "implemented", "designed", "managed", "led", "created",
            "improved", "optimised", "built", "deployed", "architected", "reduced",
            "increased", "automated", "collaborated", "delivered",
        ]
        verb_count = sum(1 for v in action_verbs if v in text_lower)
        score = min(verb_count * 8, 100)
        detail["action_verb_count"] = verb_count

    # Check for quantified achievements
    has_numbers = bool(re.search(r"\d+%|\d+\s*(?:users|records|projects|systems|services)", text_lower))
    detail["has_quantified_achievements"] = has_numbers
    if has_numbers:
        score = min(score + 10, 100)

    return score, detail


def _score_formatting(parsed: dict, raw_text: str) -> tuple:
    issues = []
    score = 100

    lines = [l for l in raw_text.split("\n") if l.strip()]

    # Check length
    word_count = len(raw_text.split())
    if word_count < 200:
        issues.append("Resume appears very short (under 200 words). Add more content.")
        score -= 20
    elif word_count > 1500:
        issues.append("Resume may be too long. Aim for concise 1–2 page resumes.")
        score -= 10

    # Check for contact info
    if not parsed.get("email"):
        issues.append("Email address missing or not detected.")
        score -= 10
    if not parsed.get("phone"):
        issues.append("Phone number missing or not detected.")
        score -= 10

    # Section detection
    essential_sections = ["experience", "education", "skills"]
    text_lower = raw_text.lower()
    for sec in essential_sections:
        if sec not in text_lower:
            issues.append(f"'{sec.title()}' section not clearly labelled.")
            score -= 5

    # Check for excessive special characters / tables (indicates formatting issues)
    special_density = len(re.findall(r"[|█▌▐▬▭■□▲▼◆◇○●]", raw_text)) / max(len(raw_text), 1)
    if special_density > 0.01:
        issues.append(
            "Resume may contain table or column layout that ATS systems cannot parse. "
            "Use a single-column format."
        )
        score -= 15

    return max(score, 0), {"issues": issues, "word_count": word_count}


def _score_projects(parsed: dict) -> tuple:
    projects = parsed.get("projects") or []
    certs = parsed.get("certifications") or []
    detail = {"project_count": len(projects), "cert_count": len(certs)}

    score = 0
    if len(projects) >= 3:
        score += 60
    elif len(projects) == 2:
        score += 45
    elif len(projects) == 1:
        score += 25

    if len(certs) >= 2:
        score += 40
    elif len(certs) == 1:
        score += 25

    # Bonus if projects have descriptions
    projects_with_desc = sum(1 for p in projects if p.get("description") and len(p["description"]) > 30)
    if projects_with_desc >= 2:
        score = min(score + 10, 100)

    if not projects and not certs:
        detail["issue"] = "No projects or certifications found."

    return min(score, 100), detail


def _score_contact(parsed: dict) -> tuple:
    score = 0
    detail = {}
    if parsed.get("full_name"):
        score += 30
    if parsed.get("email"):
        score += 30
    if parsed.get("phone"):
        score += 20
    if parsed.get("linkedin"):
        score += 10
        detail["has_linkedin"] = True
    if parsed.get("github") or parsed.get("portfolio"):
        score += 10
        detail["has_portfolio"] = True
    return min(score, 100), detail


# ── Feedback compiler ─────────────────────────────────────────────────────────

def _compile_feedback(
    skills_d, edu_d, exp_d, kw_d, fmt_d, proj_d, contact_d
) -> tuple:
    strengths = []
    weaknesses = []
    recommendations = []

    # Skills
    if skills_d.get("total_skills", 0) >= 10:
        strengths.append(f"Strong skill set with {skills_d['total_skills']} identified technical skills.")
    elif skills_d.get("issue"):
        weaknesses.append(skills_d["issue"])
        recommendations.append("Add a dedicated 'Technical Skills' section listing all relevant tools and technologies.")

    if skills_d.get("match_rate", 0) >= 70:
        strengths.append(f"Good skill alignment with job requirements ({skills_d['match_rate']}% match).")
    elif "match_rate" in skills_d and skills_d["match_rate"] < 50:
        weaknesses.append(f"Only {skills_d['match_rate']}% of required job skills are present in the resume.")
        recommendations.append("Add missing job-required skills to your skills section or demonstrate them in experience/projects.")

    # Education
    if edu_d.get("highest_degree"):
        strengths.append(f"Education: {edu_d['highest_degree']} detected.")
    if edu_d.get("issue"):
        weaknesses.append(edu_d["issue"])
        recommendations.append("Include your educational qualifications with degree, institution, and year.")

    # Experience
    years = exp_d.get("total_years", 0)
    if years >= 2:
        strengths.append(f"{years} years of work experience detected.")
    if exp_d.get("issue"):
        weaknesses.append(exp_d["issue"])
        recommendations.append(
            "Add work experience entries with job title, company, dates, and bullet-point responsibilities."
        )
    if not exp_d.get("has_descriptions"):
        recommendations.append(
            "Expand work experience descriptions with specific responsibilities and measurable outcomes."
        )

    # Keywords
    if kw_d.get("has_quantified_achievements"):
        strengths.append("Resume includes quantified achievements (numbers/percentages).")
    else:
        weaknesses.append("No quantified achievements detected.")
        recommendations.append(
            "Add measurable outcomes to work experience (e.g., 'Reduced load time by 40%', 'Managed a team of 5')."
        )

    # Formatting
    for issue in fmt_d.get("issues", []):
        weaknesses.append(issue)
    if fmt_d.get("issues"):
        recommendations.append("Review formatting for ATS compatibility: use a single-column layout, standard fonts, and clear section headings.")

    # Projects
    if proj_d.get("project_count", 0) >= 2:
        strengths.append(f"{proj_d['project_count']} projects listed.")
    elif proj_d.get("issue"):
        weaknesses.append(proj_d["issue"])
        recommendations.append(
            "Add 2–3 relevant projects with technologies used and brief descriptions of your contributions."
        )

    # Certifications
    if proj_d.get("cert_count", 0) >= 1:
        strengths.append(f"{proj_d['cert_count']} certification(s) listed.")
    else:
        recommendations.append(
            "Add industry-relevant certifications to strengthen your profile."
        )

    # Contact
    if contact_d.get("has_linkedin"):
        strengths.append("LinkedIn profile linked.")
    else:
        recommendations.append("Include your LinkedIn profile URL for greater credibility.")
    if not contact_d.get("has_portfolio"):
        recommendations.append("Add a GitHub or portfolio URL to demonstrate practical work.")

    return strengths, weaknesses, recommendations


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_resume_keywords(parsed: dict) -> set:
    keywords = set()
    for field in ["technical_skills", "programming_languages", "tools_technologies", "soft_skills"]:
        for skill in (parsed.get(field) or []):
            keywords.add(skill.lower())
    return keywords


def _extract_jd_keywords(jd_text: str) -> set:
    """Extract meaningful skill/keyword tokens from a job description."""
    text_lower = jd_text.lower()
    keywords = set()

    all_skills = TECHNICAL_SKILLS + PROGRAMMING_LANGUAGES
    for skill in all_skills:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            keywords.add(skill.lower())

    # Also extract quoted or titled terms
    for match in re.finditer(r"\b([A-Z][A-Za-z+#.]+(?:\s[A-Z][A-Za-z+#.]+){0,3})\b", jd_text):
        word = match.group(1)
        if len(word) > 2 and word not in {"The", "In", "An", "For", "And", "Or", "With"}:
            keywords.add(word.lower())

    return keywords
