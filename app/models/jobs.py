from datetime import datetime
from app import db


class RecommendedJob(db.Model):
    __tablename__ = "recommended_jobs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False)

    job_title = db.Column(db.String(200), nullable=False)
    company_name = db.Column(db.String(200), nullable=True)
    location = db.Column(db.String(150), nullable=True)
    salary_range = db.Column(db.String(100), nullable=True)
    experience_required = db.Column(db.String(50), nullable=True)
    required_skills = db.Column(db.JSON, nullable=True)
    matched_skills = db.Column(db.JSON, nullable=True)
    missing_skills = db.Column(db.JSON, nullable=True)
    compatibility_score = db.Column(db.Float, default=0.0)
    category = db.Column(db.String(50), nullable=True)   # high / moderate / skill_dev
    application_link = db.Column(db.String(512), nullable=True)
    source = db.Column(db.String(50), default="demo")    # demo / api
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<RecommendedJob {self.job_title} score={self.compatibility_score}>"


class CareerRoadmap(db.Model):
    __tablename__ = "career_roadmaps"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False)
    target_role = db.Column(db.String(150), nullable=False)

    essential_skills = db.Column(db.JSON, nullable=True)
    recommended_skills = db.Column(db.JSON, nullable=True)
    emerging_technologies = db.Column(db.JSON, nullable=True)
    tools = db.Column(db.JSON, nullable=True)
    certifications = db.Column(db.JSON, nullable=True)
    projects_to_build = db.Column(db.JSON, nullable=True)
    weekly_plan = db.Column(db.JSON, nullable=True)      # [{week: "1-2", topic: "SQL", ...}]

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<CareerRoadmap role={self.target_role}>"
