from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models.resume import Resume
from app.models.jobs import RecommendedJob, CareerRoadmap
from app.models.analysis import AnalysisHistory
from app.ml.job_recommender import recommend_jobs, generate_career_roadmap
from app.ml.skill_data import JOB_ROLE_SKILLS

jobs_bp = Blueprint("jobs", __name__, url_prefix="/jobs")


def _get_parsed_dict(ext):
    if not ext:
        return {}
    return {
        "full_name": ext.full_name,
        "email": ext.email,
        "highest_degree": ext.highest_degree,
        "technical_skills": ext.technical_skills or [],
        "programming_languages": ext.programming_languages or [],
        "soft_skills": ext.soft_skills or [],
        "tools_technologies": ext.tools_technologies or [],
        "work_experience": ext.work_experience or [],
        "total_experience_years": ext.total_experience_years or 0.0,
        "projects": ext.projects or [],
        "certifications": ext.certifications or [],
        "professional_summary": ext.professional_summary,
    }


@jobs_bp.route("/recommend/<int:resume_id>")
@login_required
def recommend(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data

    parsed_dict = _get_parsed_dict(ext)
    recs = recommend_jobs(parsed_dict)

    # Persist top recommendations
    # Clear old ones first
    RecommendedJob.query.filter_by(resume_id=resume.id).delete()
    for job in recs["recommendations"][:20]:
        rj = RecommendedJob(
            user_id=current_user.id,
            resume_id=resume.id,
            job_title=job["job_title"],
            company_name=job["company_name"],
            location=job["location"],
            salary_range=job["salary_range"],
            experience_required=job["experience_required"],
            required_skills=job["required_skills"],
            matched_skills=job["matched_skills"],
            missing_skills=job["missing_skills"],
            compatibility_score=job["compatibility_score"],
            category=job["category"],
            application_link=job["application_link"],
            source="demo",
        )
        db.session.add(rj)

    history = AnalysisHistory(
        user_id=current_user.id,
        resume_id=resume.id,
        analysis_type="job_recommend",
        result_summary={"total_jobs": recs["total_count"]},
    )
    db.session.add(history)
    db.session.commit()

    return render_template(
        "jobs/recommend.html",
        resume=resume, recs=recs,
    )


@jobs_bp.route("/roadmap/<int:resume_id>", methods=["GET", "POST"])
@login_required
def roadmap(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    roadmap_data = None
    target_role = None

    # Pre-fill from user profile
    default_role = current_user.target_role or ""

    if request.method == "POST":
        target_role = request.form.get("target_role", "").strip()
        if not target_role:
            flash("Please specify a target role.", "warning")
            return redirect(request.url)

        parsed_dict = _get_parsed_dict(ext)
        roadmap_data = generate_career_roadmap(parsed_dict, target_role)

        # Persist
        CareerRoadmap.query.filter_by(
            user_id=current_user.id, resume_id=resume.id, target_role=target_role
        ).delete()
        cr = CareerRoadmap(
            user_id=current_user.id,
            resume_id=resume.id,
            target_role=target_role,
            essential_skills=roadmap_data["essential_skills"],
            recommended_skills=roadmap_data["recommended_skills"],
            emerging_technologies=roadmap_data["emerging_technologies"],
            tools=roadmap_data["tools"],
            certifications=roadmap_data["certifications"],
            projects_to_build=roadmap_data["projects_to_build"],
            weekly_plan=roadmap_data["weekly_plan"],
        )
        db.session.add(cr)

        history = AnalysisHistory(
            user_id=current_user.id,
            resume_id=resume.id,
            analysis_type="roadmap",
            result_summary={"target_role": target_role},
        )
        db.session.add(history)
        db.session.commit()

    available_roles = list(JOB_ROLE_SKILLS.keys())

    return render_template(
        "jobs/roadmap.html",
        resume=resume, roadmap_data=roadmap_data,
        target_role=target_role, default_role=default_role,
        available_roles=available_roles,
    )
