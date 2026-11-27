# Models package – import all models so SQLAlchemy discovers them
from app.models.user import User
from app.models.resume import Resume, ExtractedResumeData
from app.models.analysis import ATSAnalysis, JobDescription, SkillAnalysis, AnalysisHistory
from app.models.jobs import RecommendedJob, CareerRoadmap
