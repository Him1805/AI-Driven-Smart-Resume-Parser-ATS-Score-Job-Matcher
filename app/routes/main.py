from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import login_required, current_user
from app.models.resume import Resume
from app.models.analysis import AnalysisHistory, ATSAnalysis

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("main/index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    # Latest resume
    latest_resume = (
        Resume.query
        .filter_by(user_id=current_user.id, is_active=True)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    # Latest ATS analysis
    latest_ats = None
    if latest_resume:
        latest_ats = (
            ATSAnalysis.query
            .filter_by(resume_id=latest_resume.id)
            .order_by(ATSAnalysis.analysed_at.desc())
            .first()
        )

    # Recent history
    history = (
        AnalysisHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .limit(5)
        .all()
    )

    # All user resumes
    all_resumes = (
        Resume.query
        .filter_by(user_id=current_user.id, is_active=True)
        .order_by(Resume.uploaded_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "main/dashboard.html",
        latest_resume=latest_resume,
        latest_ats=latest_ats,
        history=history,
        all_resumes=all_resumes,
    )


@main_bp.route("/history")
@login_required
def history():
    from flask import request
    page = int(request.args.get("page", 1))
    history_items = (
        AnalysisHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .paginate(page=page, per_page=15, error_out=False)
    )
    return render_template("main/history.html", history=history_items)
