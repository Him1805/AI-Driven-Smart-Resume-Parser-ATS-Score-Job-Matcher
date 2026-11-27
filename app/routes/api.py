"""
JSON API endpoints used by the frontend via AJAX.
"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.models.resume import Resume
from app.ml.ats_scorer import calculate_ats_score
from app.ml.job_matcher import match_resume_to_jd

api_bp = Blueprint("api", __name__)


@api_bp.route("/ats-score/<int:resume_id>", methods=["POST"])
@login_required
def api_ats(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    jd_text = request.json.get("jd_text") if request.is_json else None

    parsed = _ext_to_dict(ext)
    result = calculate_ats_score(parsed, resume.raw_text or "", jd_text)
    return jsonify(result)


@api_bp.route("/job-match/<int:resume_id>", methods=["POST"])
@login_required
def api_job_match(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data

    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400

    jd_text = request.json.get("jd_text", "")
    if not jd_text:
        return jsonify({"error": "jd_text is required"}), 400

    parsed = _ext_to_dict(ext)
    result = match_resume_to_jd(parsed, jd_text)
    return jsonify(result)


def _ext_to_dict(ext):
    if not ext:
        return {}
    return {
        "full_name": ext.full_name,
        "email": ext.email,
        "phone": ext.phone,
        "highest_degree": ext.highest_degree,
        "education": ext.education or [],
        "technical_skills": ext.technical_skills or [],
        "programming_languages": ext.programming_languages or [],
        "soft_skills": ext.soft_skills or [],
        "tools_technologies": ext.tools_technologies or [],
        "work_experience": ext.work_experience or [],
        "total_experience_years": ext.total_experience_years or 0.0,
        "projects": ext.projects or [],
        "certifications": ext.certifications or [],
        "professional_summary": ext.professional_summary,
        "linkedin": ext.linkedin,
        "github": ext.github,
    }
