from datetime import datetime
from app import db


class ATSAnalysis(db.Model):
    __tablename__ = "ats_analysis"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False, index=True)
    job_description_id = db.Column(
        db.Integer, db.ForeignKey("job_descriptions.id"), nullable=True
    )

    # Overall score
    overall_score = db.Column(db.Float, default=0.0)

    # Category scores (each out of 100, weighted in service layer)
    skills_score = db.Column(db.Float, default=0.0)        # weight 30%
    education_score = db.Column(db.Float, default=0.0)     # weight 15%
    experience_score = db.Column(db.Float, default=0.0)    # weight 15%
    keyword_score = db.Column(db.Float, default=0.0)       # weight 15%
    formatting_score = db.Column(db.Float, default=0.0)    # weight 10%
    projects_score = db.Column(db.Float, default=0.0)      # weight 10%
    contact_score = db.Column(db.Float, default=0.0)       # weight  5%

    # Detailed feedback
    strengths = db.Column(db.JSON, nullable=True)
    weaknesses = db.Column(db.JSON, nullable=True)
    missing_keywords = db.Column(db.JSON, nullable=True)
    formatting_issues = db.Column(db.JSON, nullable=True)
    recommendations = db.Column(db.JSON, nullable=True)

    # Job compatibility (when compared against a JD)
    job_compatibility_score = db.Column(db.Float, nullable=True)
    matched_skills = db.Column(db.JSON, nullable=True)
    missing_skills = db.Column(db.JSON, nullable=True)
    partial_skills = db.Column(db.JSON, nullable=True)

    analysed_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ATSAnalysis resume_id={self.resume_id} score={self.overall_score}>"


class JobDescription(db.Model):
    __tablename__ = "job_descriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    description_text = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.JSON, nullable=True)
    preferred_skills = db.Column(db.JSON, nullable=True)
    required_experience = db.Column(db.String(50), nullable=True)
    required_education = db.Column(db.String(100), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ats_analyses = db.relationship("ATSAnalysis", backref="job_description", lazy=True)

    def __repr__(self):
        return f"<JobDescription {self.title}>"


class SkillAnalysis(db.Model):
    __tablename__ = "skill_analysis"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False)
    target_role = db.Column(db.String(150), nullable=False)

    present_skills = db.Column(db.JSON, nullable=True)
    missing_skills = db.Column(db.JSON, nullable=True)
    partial_skills = db.Column(db.JSON, nullable=True)
    skill_proficiency = db.Column(db.JSON, nullable=True)  # {skill: level}

    gap_percentage = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SkillAnalysis resume_id={self.resume_id} role={self.target_role}>"


class AnalysisHistory(db.Model):
    __tablename__ = "analysis_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False)
    analysis_type = db.Column(db.String(50), nullable=False)  # ats, job_match, skill_gap
    result_summary = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<AnalysisHistory user={self.user_id} type={self.analysis_type}>"
