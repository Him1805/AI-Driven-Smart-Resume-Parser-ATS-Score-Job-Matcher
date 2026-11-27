"""
AI-powered resume parser using spaCy NLP + regex + heuristics.
Extracts: personal info, education, skills, experience, projects, certifications, achievements.
"""
import re
import logging
from typing import Optional
from datetime import datetime
from dateutil import parser as date_parser

from app.ml.skill_data import PROGRAMMING_LANGUAGES, TECHNICAL_SKILLS, SOFT_SKILLS

logger = logging.getLogger(__name__)

# Lazy-loaded NLP model
_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy model 'en_core_web_sm' not found – running without NER.")
            _nlp = None
    return _nlp


# ── Main entry point ──────────────────────────────────────────────────────────

def parse_resume(text: str) -> dict:
    """
    Parse raw resume text and return a structured dictionary.
    """
    if not text or not text.strip():
        return _empty_result()

    text = _clean_text(text)
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    result = {
        "full_name": _extract_name(text, lines),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "address": _extract_address(text),
        "linkedin": _extract_linkedin(text),
        "github": _extract_github(text),
        "portfolio": _extract_portfolio(text),
        "professional_summary": _extract_summary(text, lines),
        "education": _extract_education(text, lines),
        "technical_skills": [],
        "programming_languages": [],
        "soft_skills": [],
        "tools_technologies": [],
        "work_experience": _extract_experience(text, lines),
        "internships": [],
        "projects": _extract_projects(text, lines),
        "certifications": _extract_certifications(text, lines),
        "achievements": _extract_achievements(text, lines),
        "publications": [],
        "parse_confidence": 0.0,
    }

    # Skills extraction
    skills = _extract_skills(text)
    result["technical_skills"] = skills["technical"]
    result["programming_languages"] = skills["programming"]
    result["soft_skills"] = skills["soft"]
    result["tools_technologies"] = skills["tools"]

    # Separate internships from work experience
    result["internships"] = [
        e for e in result["work_experience"]
        if "intern" in (e.get("title") or "").lower()
    ]

    # Derive highest degree
    result["highest_degree"] = _derive_highest_degree(result["education"])
    result["college"] = _derive_college(result["education"])
    result["total_experience_years"] = _calculate_total_experience(result["work_experience"])

    # Confidence score
    result["parse_confidence"] = _calculate_confidence(result)

    return result


# ── Text cleaning ─────────────────────────────────────────────────────────────

def _clean_text(text: str) -> str:
    # Normalize unicode dashes and bullets
    text = re.sub(r"[\u2022\u2023\u25e6\u2043\u2219]", "•", text)
    text = re.sub(r"[\u2013\u2014]", "-", text)
    # Collapse excessive whitespace but preserve newlines
    text = re.sub(r"[^\S\n]+", " ", text)
    # Remove zero-width characters
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    return text.strip()


# ── Name extraction ───────────────────────────────────────────────────────────

def _extract_name(text: str, lines: list) -> Optional[str]:
    # First try spaCy NER
    nlp = _get_nlp()
    if nlp:
        doc = nlp(text[:500])
        for ent in doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                return ent.text.strip()

    # Heuristic: first non-email, non-phone, non-url line that looks like a name
    name_pattern = re.compile(r"^[A-Z][a-z]+(\s[A-Z][a-z]+){1,3}$")
    for line in lines[:8]:
        line_clean = line.strip()
        if (
            name_pattern.match(line_clean)
            and "@" not in line_clean
            and not re.search(r"\d{5,}", line_clean)
        ):
            return line_clean

    return None


# ── Contact information ───────────────────────────────────────────────────────

def _extract_email(text: str) -> Optional[str]:
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group(0).lower() if match else None


def _extract_phone(text: str) -> Optional[str]:
    patterns = [
        r"(?:\+91[\s\-]?)?[6-9]\d{9}",          # Indian mobile
        r"\+?\d[\d\s\-\(\)]{9,15}\d",             # International
    ]
    for pat in patterns:
        match = re.search(pat, text)
        if match:
            phone = re.sub(r"[\s\-\(\)]", "", match.group(0))
            if 10 <= len(phone.lstrip("+")) <= 13:
                return match.group(0).strip()
    return None


def _extract_linkedin(text: str) -> Optional[str]:
    match = re.search(
        r"(?:linkedin\.com/in/|linkedin:\s*)([A-Za-z0-9\-_]+)", text, re.IGNORECASE
    )
    if match:
        return f"linkedin.com/in/{match.group(1)}"
    return None


def _extract_github(text: str) -> Optional[str]:
    match = re.search(
        r"(?:github\.com/|github:\s*)([A-Za-z0-9\-_]+)", text, re.IGNORECASE
    )
    if match:
        return f"github.com/{match.group(1)}"
    return None


def _extract_portfolio(text: str) -> Optional[str]:
    match = re.search(
        r"(?:https?://)?(?:www\.)?(?!linkedin|github)([a-z0-9\-]+\.(?:com|io|dev|me|co)(?:/\S*)?)",
        text, re.IGNORECASE,
    )
    if match:
        return match.group(0)
    return None


def _extract_address(text: str) -> Optional[str]:
    # Look for city/state patterns or address keywords
    patterns = [
        r"(?:Address|Location|City)[\s:]+([^\n]{5,80})",
        r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)*,\s*[A-Z][a-z]+(?:\s[A-Z][a-z]+)*)\b",
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            addr = match.group(1).strip()
            if len(addr) > 5:
                return addr
    return None


# ── Professional Summary ──────────────────────────────────────────────────────

def _extract_summary(text: str, lines: list) -> Optional[str]:
    section_text = _extract_section(text, ["summary", "objective", "profile", "about me"])
    if section_text:
        # Take first 400 chars
        return section_text[:600].strip()
    return None


# ── Education ─────────────────────────────────────────────────────────────────

DEGREE_PATTERNS = [
    r"(?:B\.?Tech|B\.?E\.?|Bachelor of Technology|Bachelor of Engineering)",
    r"(?:M\.?Tech|M\.?E\.?|Master of Technology|Master of Engineering)",
    r"(?:BCA|B\.?C\.?A\.?|Bachelor of Computer Applications)",
    r"(?:MCA|M\.?C\.?A\.?|Master of Computer Applications)",
    r"(?:B\.?Sc\.?|Bachelor of Science)",
    r"(?:M\.?Sc\.?|Master of Science)",
    r"(?:MBA|Master of Business Administration)",
    r"(?:B\.?Com\.?|Bachelor of Commerce)",
    r"(?:M\.?Com\.?|Master of Commerce)",
    r"(?:Ph\.?D\.?|Doctorate|Doctor of Philosophy)",
    r"(?:Diploma|Polytechnic)",
    r"(?:12th|HSC|Higher Secondary)",
    r"(?:10th|SSC|Secondary School Certificate)",
    r"(?:B\.?A\.?|Bachelor of Arts)",
    r"(?:M\.?A\.?|Master of Arts)",
]

DEGREE_RE = re.compile("|".join(DEGREE_PATTERNS), re.IGNORECASE)

YEAR_RE = re.compile(r"\b(20\d{2}|19\d{2})\b")

GRADE_RE = re.compile(
    r"(?:CGPA|GPA|Percentage|Grade|Score|%|Marks)[:\s]*([0-9.]+\s*(?:/\s*[0-9.]+)?%?)",
    re.IGNORECASE,
)


def _extract_education(text: str, lines: list) -> list:
    section = _extract_section(text, ["education", "academic", "qualification"])
    if not section:
        section = text

    edu_list = []
    section_lines = [l.strip() for l in section.split("\n") if l.strip()]

    i = 0
    while i < len(section_lines):
        line = section_lines[i]
        degree_match = DEGREE_RE.search(line)
        if degree_match:
            entry = {
                "degree": degree_match.group(0).strip(),
                "institution": "",
                "year": "",
                "gpa": "",
                "field": "",
            }

            # Extract year from same line or next 2 lines
            year_match = YEAR_RE.search(line)
            if year_match:
                entry["year"] = year_match.group(0)

            # Extract grade from same line
            grade_match = GRADE_RE.search(line)
            if grade_match:
                entry["gpa"] = grade_match.group(1).strip()

            # Institution is likely a nearby line without a degree keyword
            context = " ".join(section_lines[max(0, i - 1): i + 3])
            inst_match = re.search(
                r"(?:University|College|Institute|School|IIT|NIT|BITS|Deemed)\s*[^,\n]*",
                context, re.IGNORECASE,
            )
            if inst_match:
                entry["institution"] = inst_match.group(0).strip()

            # Look ahead for grade/year if not found
            for j in range(i + 1, min(i + 3, len(section_lines))):
                next_line = section_lines[j]
                if not entry["year"]:
                    ym = YEAR_RE.search(next_line)
                    if ym:
                        entry["year"] = ym.group(0)
                if not entry["gpa"]:
                    gm = GRADE_RE.search(next_line)
                    if gm:
                        entry["gpa"] = gm.group(1).strip()

            edu_list.append(entry)
        i += 1

    return edu_list


# ── Skills ────────────────────────────────────────────────────────────────────

def _extract_skills(text: str) -> dict:
    text_lower = text.lower()

    programming = []
    technical = []
    soft = []
    tools = []

    for lang in PROGRAMMING_LANGUAGES:
        if re.search(r"\b" + re.escape(lang) + r"\b", text_lower):
            programming.append(lang.title() if len(lang) <= 2 else lang.capitalize())

    for skill in TECHNICAL_SKILLS:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            if skill not in PROGRAMMING_LANGUAGES:
                cap = _capitalize_skill(skill)
                # Classify into tools vs technical
                if skill in [
                    "git", "github", "gitlab", "jira", "confluence", "postman",
                    "vs code", "jupyter notebook", "excel", "power bi", "tableau",
                    "figma", "docker", "kubernetes", "terraform", "ansible",
                ]:
                    tools.append(cap)
                else:
                    technical.append(cap)

    for sk in SOFT_SKILLS:
        if re.search(r"\b" + re.escape(sk) + r"\b", text_lower):
            soft.append(sk.title())

    return {
        "programming": list(dict.fromkeys(programming)),
        "technical": list(dict.fromkeys(technical)),
        "soft": list(dict.fromkeys(soft)),
        "tools": list(dict.fromkeys(tools)),
    }


def _capitalize_skill(skill: str) -> str:
    """Proper casing for well-known skills."""
    casing_map = {
        "python": "Python", "javascript": "JavaScript", "typescript": "TypeScript",
        "nodejs": "Node.js", "node.js": "Node.js", "reactjs": "React.js",
        "react": "React", "angular": "Angular", "vue": "Vue.js",
        "next.js": "Next.js", "nuxt.js": "Nuxt.js",
        "sql": "SQL", "nosql": "NoSQL", "mysql": "MySQL",
        "postgresql": "PostgreSQL", "mongodb": "MongoDB",
        "aws": "AWS", "gcp": "GCP", "azure": "Azure",
        "html": "HTML", "css": "CSS", "html5": "HTML5", "css3": "CSS3",
        "rest api": "REST API", "graphql": "GraphQL", "nlp": "NLP",
        "power bi": "Power BI", "ci/cd": "CI/CD", "oop": "OOP", "mvc": "MVC",
    }
    return casing_map.get(skill.lower(), skill.title())


# ── Work Experience ───────────────────────────────────────────────────────────

EXPERIENCE_SECTION_KEYWORDS = [
    "experience", "employment", "work history", "professional experience", "career"
]

JOB_TITLE_PATTERNS = re.compile(
    r"\b(software engineer|developer|analyst|manager|consultant|architect|"
    r"designer|scientist|researcher|intern|lead|associate|senior|junior|"
    r"trainee|programmer|tester|qa|devops|administrator|coordinator)\b",
    re.IGNORECASE,
)

DATE_RANGE_RE = re.compile(
    r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)?[\s,]*"
    r"(20\d{2}|19\d{2})"
    r"\s*[-–to]+\s*"
    r"(?:(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)?[\s,]*(20\d{2}|19\d{2})|Present|Current|Till date)",
    re.IGNORECASE,
)


def _extract_experience(text: str, lines: list) -> list:
    section = _extract_section(text, EXPERIENCE_SECTION_KEYWORDS)
    if not section:
        section = text

    experiences = []
    section_lines = [l.strip() for l in section.split("\n") if l.strip()]

    current_exp = None
    description_lines = []

    for line in section_lines:
        date_match = DATE_RANGE_RE.search(line)
        title_match = JOB_TITLE_PATTERNS.search(line)

        if title_match or date_match:
            # Save previous entry
            if current_exp:
                current_exp["description"] = " ".join(description_lines).strip()
                experiences.append(current_exp)
                description_lines = []

            current_exp = {
                "title": "",
                "company": "",
                "start_date": "",
                "end_date": "",
                "location": "",
                "description": "",
            }

            if date_match:
                full_match = date_match.group(0)
                parts = re.split(r"\s*[-–to]+\s*", full_match, maxsplit=1)
                current_exp["start_date"] = parts[0].strip() if parts else ""
                current_exp["end_date"] = parts[1].strip() if len(parts) > 1 else "Present"

            if title_match:
                current_exp["title"] = line.strip()

            # Try to extract company from same line or next line
            company_match = re.search(
                r"(?:at|@|,)\s*([A-Z][A-Za-z0-9\s&]+(?:Pvt|Ltd|Inc|Corp|Co|LLP|Solutions|Technologies|Systems)?\.?)",
                line,
            )
            if company_match:
                current_exp["company"] = company_match.group(1).strip()

        elif current_exp is not None:
            if line.startswith("•") or line.startswith("-") or len(line) > 20:
                description_lines.append(line.lstrip("•- "))

    if current_exp:
        current_exp["description"] = " ".join(description_lines).strip()
        experiences.append(current_exp)

    return experiences


def _calculate_total_experience(experiences: list) -> float:
    total_months = 0
    for exp in experiences:
        start = exp.get("start_date", "")
        end = exp.get("end_date", "")
        if not start:
            continue
        try:
            start_dt = date_parser.parse(start, default=datetime(2020, 1, 1))
            if end and end.lower() not in ("present", "current", "till date"):
                end_dt = date_parser.parse(end, default=datetime(2020, 1, 1))
            else:
                end_dt = datetime.now()
            diff = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
            total_months += max(0, diff)
        except Exception:
            pass
    return round(total_months / 12, 1)


# ── Projects ──────────────────────────────────────────────────────────────────

def _extract_projects(text: str, lines: list) -> list:
    section = _extract_section(text, ["project", "personal projects", "academic projects"])
    if not section:
        return []

    projects = []
    section_lines = [l.strip() for l in section.split("\n") if l.strip()]

    current_proj = None
    desc_lines = []

    for line in section_lines:
        # New project if line is short and title-cased or has a separator
        is_title = (
            len(line.split()) <= 8
            and not line.startswith("•")
            and re.search(r"[A-Z]", line)
            and not re.search(r"\d{4}", line)
        )

        if is_title and current_proj is None:
            current_proj = {"name": line, "description": "", "technologies": []}
            desc_lines = []
        elif is_title and current_proj:
            current_proj["description"] = " ".join(desc_lines)
            current_proj["technologies"] = _extract_tech_from_text(current_proj["description"])
            projects.append(current_proj)
            current_proj = {"name": line, "description": "", "technologies": []}
            desc_lines = []
        elif current_proj:
            desc_lines.append(line.lstrip("•- "))

    if current_proj:
        current_proj["description"] = " ".join(desc_lines)
        current_proj["technologies"] = _extract_tech_from_text(current_proj["description"])
        projects.append(current_proj)

    return projects[:8]  # Max 8 projects


def _extract_tech_from_text(text: str) -> list:
    all_skills = PROGRAMMING_LANGUAGES + TECHNICAL_SKILLS
    found = []
    text_lower = text.lower()
    for skill in all_skills:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            found.append(_capitalize_skill(skill))
    return list(dict.fromkeys(found))[:8]


# ── Certifications ────────────────────────────────────────────────────────────

CERT_PATTERNS = [
    r"(?:Certified|Certificate|Certification|Credential|AWS|Azure|Google|Oracle|"
    r"Microsoft|Cisco|CompTIA|PMI|PMP|CBAP|CFA|CPA|Professional)\s+[A-Za-z\s\-/()]+",
    r"[A-Za-z\s\-]+(?:Certification|Certificate|Specialization)\b",
]


def _extract_certifications(text: str, lines: list) -> list:
    section = _extract_section(text, ["certif", "credential", "accreditation", "license"])
    if not section:
        return []

    certs = []
    for line in section.split("\n"):
        line = line.strip().lstrip("•- ")
        if len(line) > 10 and not _is_section_header(line):
            # Quick sanity check: should look like a cert name
            if any(
                kw in line.lower()
                for kw in [
                    "certif", "credential", "aws", "azure", "google", "oracle",
                    "microsoft", "cisco", "comptia", "specialization", "professional",
                    "associate", "expert", "foundational",
                ]
            ):
                certs.append({"name": line, "issuer": "", "year": _extract_year_from_text(line)})
            elif len(line.split()) >= 2 and len(line) < 120:
                certs.append({"name": line, "issuer": "", "year": ""})

    return certs[:10]


def _extract_year_from_text(text: str) -> str:
    match = YEAR_RE.search(text)
    return match.group(0) if match else ""


# ── Achievements ──────────────────────────────────────────────────────────────

def _extract_achievements(text: str, lines: list) -> list:
    section = _extract_section(
        text, ["achievement", "award", "honor", "recognition", "accomplishment"]
    )
    if not section:
        return []

    items = []
    for line in section.split("\n"):
        line = line.strip().lstrip("•- ")
        if len(line) > 10 and not _is_section_header(line):
            items.append(line)

    return items[:10]


# ── Section extractor helper ──────────────────────────────────────────────────

def _extract_section(text: str, keywords: list) -> Optional[str]:
    """
    Find the section in resume text that starts with one of the keywords.
    Returns that section's text up to the next section header.
    """
    # Build a regex that matches a section heading line
    kw_pattern = "|".join(re.escape(k) for k in keywords)
    section_pattern = re.compile(
        rf"(?:^|\n)[ \t]*(?:{kw_pattern})[:\s]*\n",
        re.IGNORECASE | re.MULTILINE,
    )

    next_section_pattern = re.compile(
        r"\n[ \t]*(?:education|experience|skills|projects|certif|achievement|"
        r"award|publication|reference|summary|objective|work|employment|"
        r"internship|training|volunteer|language|interest|hobby)[:\s]*\n",
        re.IGNORECASE,
    )

    match = section_pattern.search(text)
    if not match:
        return None

    start = match.end()
    # Find next section
    next_match = next_section_pattern.search(text, start)
    end = next_match.start() if next_match else len(text)

    return text[start:end].strip()


def _is_section_header(line: str) -> bool:
    headers = {
        "education", "skills", "experience", "projects", "certifications",
        "achievements", "summary", "objective", "references", "publications",
        "awards", "interests", "languages",
    }
    return line.lower().strip(": ") in headers


# ── Derived fields ────────────────────────────────────────────────────────────

def _derive_highest_degree(education: list) -> str:
    from app.ml.skill_data import EDUCATION_WEIGHTS

    best = ""
    best_score = 0
    for edu in education:
        deg = (edu.get("degree") or "").lower()
        for key, score in EDUCATION_WEIGHTS.items():
            if key in deg and score > best_score:
                best_score = score
                best = edu.get("degree", "")
    return best


def _derive_college(education: list) -> str:
    if education:
        for edu in education:
            if edu.get("institution"):
                return edu["institution"]
    return ""


# ── Confidence score ──────────────────────────────────────────────────────────

def _calculate_confidence(result: dict) -> float:
    score = 0
    checks = [
        (result.get("full_name"), 15),
        (result.get("email"), 15),
        (result.get("phone"), 10),
        (result.get("education"), 15),
        (result.get("technical_skills") or result.get("programming_languages"), 20),
        (result.get("work_experience"), 15),
        (result.get("professional_summary"), 10),
    ]
    for value, weight in checks:
        if value:
            score += weight
    return round(score / 100, 2)


def _empty_result() -> dict:
    return {
        "full_name": None, "email": None, "phone": None, "address": None,
        "linkedin": None, "github": None, "portfolio": None,
        "professional_summary": None, "education": [], "highest_degree": "",
        "college": "", "technical_skills": [], "programming_languages": [],
        "soft_skills": [], "tools_technologies": [], "work_experience": [],
        "total_experience_years": 0.0, "internships": [], "projects": [],
        "certifications": [], "achievements": [], "publications": [],
        "parse_confidence": 0.0,
    }
