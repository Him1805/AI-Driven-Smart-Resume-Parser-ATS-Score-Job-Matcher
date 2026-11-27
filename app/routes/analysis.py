import logging
from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, jsonify
)
from flask_login import login_required, current_user
from app import db
from app.models.resume import Resume
from app.models.analysis import ATSAnalysis, JobDescription, SkillAnalysis, AnalysisHistory
from app.ml.ats_scorer import calculate_ats_score
from app.ml.job_matcher import match_resume_to_jd
from app.ml.skill_gap_analyzer import analyze_skill_gap

logger = logging.getLogger(__name__)
analysis_bp = Blueprint("analysis", __name__, url_prefix="/analysis")


def _get_parsed_dict(ext):
    """Convert ExtractedResumeData model to dict for ML functions."""
    if not ext:
        return {}
    return {
        "full_name": ext.full_name,
        "email": ext.email,
        "phone": ext.phone,
        "education": ext.education or [],
        "highest_degree": ext.highest_degree,
        "college": ext.college,
        "technical_skills": ext.technical_skills or [],
        "programming_languages": ext.programming_languages or [],
        "soft_skills": ext.soft_skills or [],
        "tools_technologies": ext.tools_technologies or [],
        "work_experience": ext.work_experience or [],
        "total_experience_years": ext.total_experience_years or 0.0,
        "projects": ext.projects or [],
        "certifications": ext.certifications or [],
        "achievements": ext.achievements or [],
        "professional_summary": ext.professional_summary,
        "linkedin": ext.linkedin,
        "github": ext.github,
        "portfolio": ext.portfolio,
    }


# ── ATS Score ─────────────────────────────────────────────────────────────────

@analysis_bp.route("/ats/<int:resume_id>", methods=["GET", "POST"])
@login_required
def ats_score(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data

    jd_text = None
    if request.method == "POST":
        jd_text = request.form.get("job_description", "").strip() or None

    # Run scoring
    parsed_dict = _get_parsed_dict(ext)
    raw_text = resume.raw_text or ""
    result = calculate_ats_score(parsed_dict, raw_text, jd_text)

    # Persist result
    ats = ATSAnalysis(
        resume_id=resume.id,
        overall_score=result["overall_score"],
        skills_score=result["category_scores"]["skills_score"],
        education_score=result["category_scores"]["education_score"],
        experience_score=result["category_scores"]["experience_score"],
        keyword_score=result["category_scores"]["keyword_score"],
        formatting_score=result["category_scores"]["formatting_score"],
        projects_score=result["category_scores"]["projects_score"],
        contact_score=result["category_scores"]["contact_score"],
        strengths=result["strengths"],
        weaknesses=result["weaknesses"],
        missing_keywords=result["missing_keywords"],
        formatting_issues=result["formatting_issues"],
        recommendations=result["recommendations"],
    )
    db.session.add(ats)

    history = AnalysisHistory(
        user_id=current_user.id,
        resume_id=resume.id,
        analysis_type="ats",
        result_summary={
            "overall_score": result["overall_score"],
            "resume_name": resume.original_filename,
        },
    )
    db.session.add(history)
    db.session.commit()

    return render_template(
        "analysis/ats_score.html",
        resume=resume, result=result, ats=ats,
    )


# ── Job Description Matching ──────────────────────────────────────────────────

@analysis_bp.route("/job-match/<int:resume_id>", methods=["GET", "POST"])
@login_required
def job_match(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    result = None
    jd = None

    if request.method == "POST":
        jd_title = request.form.get("jd_title", "").strip()
        jd_company = request.form.get("jd_company", "").strip()
        jd_text = request.form.get("jd_text", "").strip()

        if not jd_text or len(jd_text) < 50:
            flash("Please paste a complete job description (at least 50 characters).", "warning")
            return redirect(request.url)

        # Save JD
        jd = JobDescription(
            user_id=current_user.id,
            title=jd_title or "Job Description",
            company=jd_company or "Unknown Company",
            description_text=jd_text,
        )
        db.session.add(jd)
        db.session.flush()

        parsed_dict = _get_parsed_dict(ext)
        result = match_resume_to_jd(parsed_dict, jd_text)

        # Update ATS analysis with job compat score
        ats = ATSAnalysis(
            resume_id=resume.id,
            job_description_id=jd.id,
            overall_score=0,  # JD match doesn't recalculate full ATS
            job_compatibility_score=result["compatibility_score"],
            matched_skills=result["matched_skills"],
            missing_skills=result["missing_skills"],
            partial_skills=[p.get("missing") for p in result["partial_skills"]],
        )
        db.session.add(ats)

        history = AnalysisHistory(
            user_id=current_user.id,
            resume_id=resume.id,
            analysis_type="job_match",
            result_summary={
                "compatibility_score": result["compatibility_score"],
                "jd_title": jd.title,
            },
        )
        db.session.add(history)
        db.session.commit()

    return render_template(
        "analysis/job_match.html",
        resume=resume, result=result, jd=jd,
    )


# ── Skill Gap Analysis ────────────────────────────────────────────────────────

@analysis_bp.route("/skill-gap/<int:resume_id>", methods=["GET", "POST"])
@login_required
def skill_gap(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    result = None
    target_role = None

    if request.method == "POST":
        target_role = request.form.get("target_role", "").strip()
        if not target_role:
            flash("Please specify a target job role.", "warning")
            return redirect(request.url)

        parsed_dict = _get_parsed_dict(ext)
        result = analyze_skill_gap(parsed_dict, target_role)

        # Persist
        skill_analysis = SkillAnalysis(
            resume_id=resume.id,
            target_role=target_role,
            present_skills=[s["skill"] for s in result.get("present_skills", [])],
            missing_skills=result.get("all_missing", []),
            partial_skills=[p["required"] for p in result.get("partial_skills", [])],
            skill_proficiency=result.get("skill_proficiency", {}),
            gap_percentage=result.get("gap_percentage", 0.0),
        )
        db.session.add(skill_analysis)

        history = AnalysisHistory(
            user_id=current_user.id,
            resume_id=resume.id,
            analysis_type="skill_gap",
            result_summary={
                "target_role": target_role,
                "gap_percentage": result.get("gap_percentage", 0.0),
            },
        )
        db.session.add(history)
        db.session.commit()

    from app.ml.skill_data import JOB_ROLE_SKILLS
    available_roles = list(JOB_ROLE_SKILLS.keys())

    return render_template(
        "analysis/skill_gap.html",
        resume=resume, result=result,
        target_role=target_role, available_roles=available_roles,
    )


# ── Resume Improvement Suggestions ───────────────────────────────────────────

@analysis_bp.route("/improve/<int:resume_id>")
@login_required
def improve(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data

    # Get latest ATS analysis
    latest_ats = (
        ATSAnalysis.query
        .filter_by(resume_id=resume.id)
        .order_by(ATSAnalysis.analysed_at.desc())
        .first()
    )

    suggestions = _build_improvement_suggestions(ext, latest_ats)

    return render_template(
        "analysis/improve.html",
        resume=resume, ext=ext, suggestions=suggestions, ats=latest_ats,
    )


def _build_improvement_suggestions(ext, ats) -> list:
    suggestions = []

    if not ext:
        return [{"category": "General", "text": "Upload a resume to get personalised suggestions."}]

    if not ext.professional_summary:
        suggestions.append({
            "category": "Professional Summary",
            "text": "Add a 3–4 sentence professional summary at the top of your resume highlighting your key skills, experience, and career goals.",
            "priority": "high",
        })
    elif len((ext.professional_summary or "")) < 100:
        suggestions.append({
            "category": "Professional Summary",
            "text": "Expand your professional summary. It is currently too brief. Mention specific skills, achievements, and your target role.",
            "priority": "medium",
        })

    all_skills = (ext.technical_skills or []) + (ext.programming_languages or [])
    if len(all_skills) < 5:
        suggestions.append({
            "category": "Technical Skills",
            "text": "Add more technical skills. List all tools, programming languages, frameworks, and platforms you have used.",
            "priority": "high",
        })

    if not ext.work_experience or len(ext.work_experience) == 0:
        suggestions.append({
            "category": "Work Experience",
            "text": "Add work experience or internship details. Include job title, company, dates, location, and bullet-point responsibilities.",
            "priority": "high",
        })
    else:
        shallow_exps = [e for e in ext.work_experience if not e.get("description") or len(e.get("description", "")) < 50]
        if shallow_exps:
            suggestions.append({
                "category": "Work Experience",
                "text": "Expand work experience descriptions. Add specific responsibilities and use action verbs (e.g., Developed, Managed, Improved). Include measurable outcomes where possible.",
                "priority": "medium",
            })

    if not ext.projects or len(ext.projects) == 0:
        suggestions.append({
            "category": "Projects",
            "text": "Add 2–3 technical projects. Include project name, technologies used, your role, and key outcomes.",
            "priority": "high",
        })

    if not ext.certifications or len(ext.certifications) == 0:
        suggestions.append({
            "category": "Certifications",
            "text": "Add industry-recognised certifications. Even free online certifications (Google, Coursera, Microsoft Learn) add credibility.",
            "priority": "medium",
        })

    if not ext.linkedin:
        suggestions.append({
            "category": "Contact Information",
            "text": "Add your LinkedIn profile URL to establish a professional online presence.",
            "priority": "medium",
        })

    if not ext.github and not ext.portfolio:
        suggestions.append({
            "category": "Portfolio / GitHub",
            "text": "Add your GitHub profile or portfolio website to showcase practical work.",
            "priority": "medium",
        })

    if not ext.achievements or len(ext.achievements) == 0:
        suggestions.append({
            "category": "Achievements",
            "text": "Add measurable achievements. Examples: 'Improved API response time by 40%', 'Led a team of 4 to deliver a project 2 weeks ahead of schedule'.",
            "priority": "low",
        })

    if ats:
        for rec in (ats.recommendations or []):
            suggestions.append({
                "category": "ATS Optimisation",
                "text": rec,
                "priority": "medium",
            })

    return suggestions
