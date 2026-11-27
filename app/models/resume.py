from datetime import datetime
from app import db


class Resume(db.Model):
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)
    file_size = db.Column(db.Integer, nullable=True)
    raw_text = db.Column(db.Text, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    extracted_data = db.relationship(
        "ExtractedResumeData",
        backref="resume",
        lazy=True,
        uselist=False,
        cascade="all, delete-orphan",
    )
    ats_analyses = db.relationship(
        "ATSAnalysis", backref="resume", lazy=True, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Resume {self.original_filename}>"


class ExtractedResumeData(db.Model):
    __tablename__ = "extracted_resume_data"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False, unique=True)

    # Personal Information
    full_name = db.Column(db.String(150), nullable=True)
    email = db.Column(db.String(150), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    address = db.Column(db.Text, nullable=True)
    linkedin = db.Column(db.String(255), nullable=True)
    github = db.Column(db.String(255), nullable=True)
    portfolio = db.Column(db.String(255), nullable=True)

    # Education
    education = db.Column(db.JSON, nullable=True)        # List of dicts
    highest_degree = db.Column(db.String(100), nullable=True)
    college = db.Column(db.String(255), nullable=True)

    # Skills
    technical_skills = db.Column(db.JSON, nullable=True)      # List of strings
    programming_languages = db.Column(db.JSON, nullable=True)
    soft_skills = db.Column(db.JSON, nullable=True)
    tools_technologies = db.Column(db.JSON, nullable=True)

    # Experience
    work_experience = db.Column(db.JSON, nullable=True)        # List of dicts
    total_experience_years = db.Column(db.Float, default=0.0)
    internships = db.Column(db.JSON, nullable=True)

    # Projects & Achievements
    projects = db.Column(db.JSON, nullable=True)
    certifications = db.Column(db.JSON, nullable=True)
    achievements = db.Column(db.JSON, nullable=True)
    publications = db.Column(db.JSON, nullable=True)

    # Summary
    professional_summary = db.Column(db.Text, nullable=True)

    # Parsing metadata
    parsed_at = db.Column(db.DateTime, default=datetime.utcnow)
    parse_confidence = db.Column(db.Float, default=0.0)

    def __repr__(self):
        return f"<ExtractedData resume_id={self.resume_id}>"
