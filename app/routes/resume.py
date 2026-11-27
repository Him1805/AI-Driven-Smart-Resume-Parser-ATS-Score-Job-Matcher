import json
import logging
from flask import (
    Blueprint, render_template, redirect, url_for, flash,
    request, current_app, jsonify, send_file
)
from flask_login import login_required, current_user
from app import db
from app.models.resume import Resume, ExtractedResumeData
from app.models.analysis import AnalysisHistory
from app.utils.file_handler import save_uploaded_file, extract_text_from_file, delete_file
from app.ml.resume_parser import parse_resume
import io

logger = logging.getLogger(__name__)
resume_bp = Blueprint("resume", __name__, url_prefix="/resume")


@resume_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        if "resume_file" not in request.files:
            flash("No file selected.", "danger")
            return redirect(request.url)

        file = request.files["resume_file"]
        if not file or not file.filename:
            flash("No file selected.", "danger")
            return redirect(request.url)

        try:
            file_info = save_uploaded_file(file)
        except ValueError as e:
            flash(str(e), "danger")
            return redirect(request.url)

        # Extract text
        try:
            raw_text = extract_text_from_file(file_info["file_path"], file_info["file_type"])
        except Exception as e:
            delete_file(file_info["file_path"])
            flash(f"Could not read file: {str(e)}", "danger")
            return redirect(request.url)

        if not raw_text or len(raw_text.strip()) < 50:
            delete_file(file_info["file_path"])
            flash("The uploaded file appears to be empty or unreadable.", "warning")
            return redirect(request.url)

        # Save Resume record
        resume = Resume(
            user_id=current_user.id,
            filename=file_info["filename"],
            original_filename=file_info["original_filename"],
            file_path=file_info["file_path"],
            file_type=file_info["file_type"],
            file_size=file_info["file_size"],
            raw_text=raw_text,
        )
        db.session.add(resume)
        db.session.flush()  # get resume.id

        # Parse resume
        try:
            parsed = parse_resume(raw_text)
        except Exception as e:
            logger.error("Parse error: %s", e)
            parsed = {}

        # Save extracted data
        ext_data = ExtractedResumeData(
            resume_id=resume.id,
            full_name=parsed.get("full_name"),
            email=parsed.get("email"),
            phone=parsed.get("phone"),
            address=parsed.get("address"),
            linkedin=parsed.get("linkedin"),
            github=parsed.get("github"),
            portfolio=parsed.get("portfolio"),
            education=parsed.get("education"),
            highest_degree=parsed.get("highest_degree"),
            college=parsed.get("college"),
            technical_skills=parsed.get("technical_skills"),
            programming_languages=parsed.get("programming_languages"),
            soft_skills=parsed.get("soft_skills"),
            tools_technologies=parsed.get("tools_technologies"),
            work_experience=parsed.get("work_experience"),
            total_experience_years=parsed.get("total_experience_years", 0.0),
            internships=parsed.get("internships"),
            projects=parsed.get("projects"),
            certifications=parsed.get("certifications"),
            achievements=parsed.get("achievements"),
            professional_summary=parsed.get("professional_summary"),
            parse_confidence=parsed.get("parse_confidence", 0.0),
        )
        db.session.add(ext_data)

        # Log history
        history = AnalysisHistory(
            user_id=current_user.id,
            resume_id=resume.id,
            analysis_type="upload",
            result_summary={"filename": file_info["original_filename"]},
        )
        db.session.add(history)
        db.session.commit()

        flash("Resume uploaded and parsed successfully!", "success")
        return redirect(url_for("resume.view_parsed", resume_id=resume.id))

    return render_template("resume/upload.html")


@resume_bp.route("/<int:resume_id>")
@login_required
def view_parsed(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    return render_template("resume/parsed_result.html", resume=resume, ext=ext)


@resume_bp.route("/<int:resume_id>/edit", methods=["GET", "POST"])
@login_required
def edit_parsed(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data

    if request.method == "POST":
        ext.full_name = request.form.get("full_name", "").strip() or ext.full_name
        ext.email = request.form.get("email", "").strip() or ext.email
        ext.phone = request.form.get("phone", "").strip() or ext.phone
        ext.address = request.form.get("address", "").strip() or None
        ext.linkedin = request.form.get("linkedin", "").strip() or None
        ext.github = request.form.get("github", "").strip() or None
        ext.professional_summary = request.form.get("professional_summary", "").strip() or None

        # Skills (comma-separated)
        def parse_csv(val):
            return [s.strip() for s in val.split(",") if s.strip()] if val else []

        ext.technical_skills = parse_csv(request.form.get("technical_skills", ""))
        ext.programming_languages = parse_csv(request.form.get("programming_languages", ""))
        ext.soft_skills = parse_csv(request.form.get("soft_skills", ""))
        ext.tools_technologies = parse_csv(request.form.get("tools_technologies", ""))

        db.session.commit()
        flash("Extracted information updated.", "success")
        return redirect(url_for("resume.view_parsed", resume_id=resume_id))

    return render_template("resume/edit_parsed.html", resume=resume, ext=ext)


@resume_bp.route("/<int:resume_id>/delete", methods=["POST"])
@login_required
def delete_resume(resume_id):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    delete_file(resume.file_path)
    resume.is_active = False
    db.session.commit()
    flash("Resume deleted.", "info")
    return redirect(url_for("main.dashboard"))


@resume_bp.route("/<int:resume_id>/download/<format>")
@login_required
def download_resume(resume_id, format):
    resume = Resume.query.filter_by(id=resume_id, user_id=current_user.id).first_or_404()
    ext = resume.extracted_data
    if not ext:
        flash("No extracted data available to generate a resume.", "warning")
        return redirect(url_for("resume.view_parsed", resume_id=resume_id))

    data = {
        "full_name": ext.full_name,
        "email": ext.email,
        "phone": ext.phone,
        "address": ext.address,
        "linkedin": ext.linkedin,
        "professional_summary": ext.professional_summary,
        "technical_skills": ext.technical_skills,
        "programming_languages": ext.programming_languages,
        "tools_technologies": ext.tools_technologies,
        "work_experience": ext.work_experience,
        "education": ext.education,
        "projects": ext.projects,
        "certifications": ext.certifications,
        "achievements": ext.achievements,
    }

    if format == "pdf":
        from app.utils.pdf_generator import generate_resume_pdf
        pdf_bytes = generate_resume_pdf(data)
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"{ext.full_name or 'resume'}_improved.pdf",
        )
    elif format == "docx":
        from app.utils.pdf_generator import generate_resume_docx
        docx_bytes = generate_resume_docx(data)
        return send_file(
            io.BytesIO(docx_bytes),
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            as_attachment=True,
            download_name=f"{ext.full_name or 'resume'}_improved.docx",
        )
    else:
        flash("Invalid format.", "danger")
        return redirect(url_for("resume.view_parsed", resume_id=resume_id))
