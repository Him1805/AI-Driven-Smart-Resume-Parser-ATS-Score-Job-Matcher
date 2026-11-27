"""
Static knowledge base of skills, job roles, and career roadmaps.
Used by the parser, ATS scorer, skill-gap analyser, and recommendation engine.
"""

# ── Master skill lists ────────────────────────────────────────────────────────

PROGRAMMING_LANGUAGES = [
    "python", "java", "javascript", "typescript", "c", "c++", "c#", "r", "go", "golang",
    "rust", "kotlin", "swift", "ruby", "php", "scala", "perl", "matlab", "dart", "julia",
    "haskell", "lua", "bash", "shell", "vba", "groovy", "objective-c", "cobol", "fortran",
    "assembly", "sql", "plsql", "tsql",
]

TECHNICAL_SKILLS = [
    # Web development
    "html", "css", "html5", "css3", "bootstrap", "tailwind", "sass", "less",
    "react", "angular", "vue", "next.js", "nuxt.js", "svelte", "jquery",
    "node.js", "express", "django", "flask", "fastapi", "spring", "spring boot",
    "asp.net", "laravel", "rails", "ruby on rails",
    # Databases
    "mysql", "postgresql", "sqlite", "mongodb", "redis", "cassandra", "oracle",
    "sql server", "mssql", "dynamodb", "elasticsearch", "neo4j", "firebase",
    # Cloud & DevOps
    "aws", "azure", "gcp", "google cloud", "heroku", "docker", "kubernetes",
    "terraform", "ansible", "jenkins", "github actions", "circleci", "gitlab ci",
    "linux", "unix", "nginx", "apache",
    # Data Science / ML
    "machine learning", "deep learning", "neural networks", "natural language processing",
    "nlp", "computer vision", "data analysis", "data science", "statistics",
    "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn", "xgboost",
    "lightgbm", "catboost", "hugging face", "transformers", "bert", "gpt",
    "pandas", "numpy", "scipy", "matplotlib", "seaborn", "plotly",
    "power bi", "tableau", "excel", "advanced excel", "looker", "qlik",
    "data visualization", "data warehousing", "etl", "dbt",
    "hadoop", "spark", "hive", "kafka", "airflow", "snowflake", "databricks",
    # Concepts
    "rest api", "graphql", "microservices", "mvc", "oop", "agile", "scrum",
    "git", "github", "gitlab", "bitbucket", "jira", "confluence", "postman",
    "unit testing", "tdd", "ci/cd", "devops",
    # Networking / Security
    "networking", "cybersecurity", "ethical hacking", "penetration testing",
    "cryptography", "ssl", "firewalls",
    # Mobile
    "android", "ios", "react native", "flutter",
    # Other
    "blockchain", "solidity", "iot", "embedded systems", "arduino",
]

SOFT_SKILLS = [
    "communication", "teamwork", "leadership", "problem solving", "critical thinking",
    "time management", "adaptability", "creativity", "attention to detail",
    "analytical thinking", "decision making", "collaboration", "presentation",
    "project management", "conflict resolution", "mentoring", "negotiation",
    "customer service", "research", "documentation",
]

# ── Job role → required skills mapping ───────────────────────────────────────

JOB_ROLE_SKILLS = {
    "data analyst": {
        "essential": ["sql", "python", "excel", "data visualization", "statistics"],
        "recommended": ["power bi", "tableau", "pandas", "numpy", "data warehousing", "etl"],
        "emerging": ["dbt", "snowflake", "databricks", "looker"],
        "tools": ["excel", "power bi", "tableau", "jupyter notebook"],
        "certifications": [
            "Google Data Analytics Professional Certificate",
            "Microsoft Power BI Data Analyst (PL-300)",
            "Tableau Desktop Specialist",
        ],
        "experience_years": "0-2",
        "salary_range": "₹3–8 LPA",
    },
    "data scientist": {
        "essential": ["python", "machine learning", "statistics", "sql", "pandas", "numpy"],
        "recommended": [
            "deep learning", "scikit-learn", "tensorflow", "pytorch", "data visualization",
            "feature engineering",
        ],
        "emerging": ["hugging face", "mlops", "databricks", "vertex ai"],
        "tools": ["jupyter notebook", "vs code", "git", "mlflow"],
        "certifications": [
            "IBM Data Science Professional Certificate",
            "AWS Certified Machine Learning Specialty",
            "Google Professional Machine Learning Engineer",
        ],
        "experience_years": "1-4",
        "salary_range": "₹5–18 LPA",
    },
    "machine learning engineer": {
        "essential": [
            "python", "machine learning", "deep learning", "tensorflow", "pytorch",
            "scikit-learn", "mlops",
        ],
        "recommended": [
            "kubernetes", "docker", "cloud platforms", "rest api", "feature stores",
        ],
        "emerging": ["llmops", "hugging face", "vertex ai", "sagemaker", "ray"],
        "tools": ["git", "docker", "kubernetes", "mlflow", "airflow"],
        "certifications": [
            "AWS Certified Machine Learning Specialty",
            "Google Professional ML Engineer",
            "Deep Learning Specialization (Coursera)",
        ],
        "experience_years": "2-5",
        "salary_range": "₹8–25 LPA",
    },
    "ai engineer": {
        "essential": [
            "python", "deep learning", "nlp", "computer vision", "pytorch", "tensorflow",
        ],
        "recommended": [
            "llm fine-tuning", "rag", "langchain", "vector databases", "rest api",
        ],
        "emerging": ["langchain", "llama index", "openai api", "multimodal ai"],
        "tools": ["git", "docker", "kubernetes", "hugging face", "pinecone"],
        "certifications": [
            "Google Professional ML Engineer",
            "AWS Certified AI Practitioner",
            "Generative AI with LLMs (Coursera)",
        ],
        "experience_years": "2-6",
        "salary_range": "₹10–30 LPA",
    },
    "python developer": {
        "essential": ["python", "django", "flask", "rest api", "sql", "git"],
        "recommended": ["docker", "fastapi", "postgresql", "redis", "celery", "aws"],
        "emerging": ["async python", "pydantic", "fastapi", "sqlmodel"],
        "tools": ["git", "postman", "docker", "vs code"],
        "certifications": [
            "Python Institute PCEP/PCAP",
            "AWS Certified Developer – Associate",
        ],
        "experience_years": "1-3",
        "salary_range": "₹4–15 LPA",
    },
    "web developer": {
        "essential": ["html", "css", "javascript", "react", "node.js", "git"],
        "recommended": ["typescript", "next.js", "rest api", "mongodb", "sql"],
        "emerging": ["next.js", "tailwind", "edge functions", "web components"],
        "tools": ["git", "vs code", "figma", "postman", "chrome devtools"],
        "certifications": [
            "Meta Front-End Developer Professional Certificate",
            "AWS Certified Developer – Associate",
        ],
        "experience_years": "0-3",
        "salary_range": "₹3–12 LPA",
    },
    "full stack developer": {
        "essential": [
            "html", "css", "javascript", "react", "node.js", "sql", "rest api", "git",
        ],
        "recommended": [
            "typescript", "next.js", "mongodb", "postgresql", "docker", "aws",
        ],
        "emerging": ["edge computing", "serverless", "bun.js", "deno"],
        "tools": ["git", "docker", "postman", "figma", "vs code"],
        "certifications": [
            "Meta Full-Stack Engineer Professional Certificate",
            "AWS Certified Developer – Associate",
        ],
        "experience_years": "1-4",
        "salary_range": "₹5–18 LPA",
    },
    "software developer": {
        "essential": ["programming", "data structures", "algorithms", "git", "oop"],
        "recommended": ["system design", "sql", "rest api", "unit testing", "agile"],
        "emerging": ["cloud native", "microservices", "event-driven architecture"],
        "tools": ["git", "jira", "vs code", "postman"],
        "certifications": [
            "Oracle Certified Professional Java SE",
            "AWS Certified Developer – Associate",
        ],
        "experience_years": "0-4",
        "salary_range": "₹4–15 LPA",
    },
    "business analyst": {
        "essential": ["sql", "excel", "data analysis", "requirements gathering", "documentation"],
        "recommended": ["power bi", "tableau", "jira", "agile", "process modeling"],
        "emerging": ["power platform", "process mining", "low-code tools"],
        "tools": ["excel", "jira", "confluence", "power bi", "visio"],
        "certifications": [
            "CBAP (Certified Business Analysis Professional)",
            "PMI-PBA",
            "Microsoft Power BI Data Analyst (PL-300)",
        ],
        "experience_years": "1-4",
        "salary_range": "₹4–12 LPA",
    },
    "database administrator": {
        "essential": ["sql", "mysql", "postgresql", "database design", "backup & recovery"],
        "recommended": [
            "oracle", "sql server", "mongodb", "redis", "performance tuning",
            "query optimization",
        ],
        "emerging": ["cloud databases", "nosql", "distributed databases"],
        "tools": ["mysql workbench", "dbeaver", "sql server management studio"],
        "certifications": [
            "Oracle Database Administrator Certified Professional",
            "Microsoft Certified: Azure Database Administrator Associate",
        ],
        "experience_years": "2-6",
        "salary_range": "₹4–14 LPA",
    },
    "devops engineer": {
        "essential": ["linux", "docker", "kubernetes", "ci/cd", "git", "bash"],
        "recommended": ["aws", "terraform", "ansible", "jenkins", "monitoring"],
        "emerging": ["gitops", "platform engineering", "ebpf", "wasm"],
        "tools": ["git", "jenkins", "prometheus", "grafana", "elk stack"],
        "certifications": [
            "AWS Certified DevOps Engineer – Professional",
            "Certified Kubernetes Administrator (CKA)",
            "HashiCorp Certified Terraform Associate",
        ],
        "experience_years": "2-5",
        "salary_range": "₹6–20 LPA",
    },
    "cloud engineer": {
        "essential": ["aws", "azure", "linux", "networking", "docker", "terraform"],
        "recommended": ["kubernetes", "ci/cd", "python", "ansible", "security"],
        "emerging": ["multi-cloud", "finops", "serverless", "service mesh"],
        "tools": ["aws console", "terraform", "kubectl", "git"],
        "certifications": [
            "AWS Certified Solutions Architect – Associate",
            "Microsoft Certified: Azure Administrator Associate",
            "Google Associate Cloud Engineer",
        ],
        "experience_years": "2-5",
        "salary_range": "₹6–22 LPA",
    },
}

# ── Learning roadmaps ─────────────────────────────────────────────────────────

LEARNING_ROADMAPS = {
    "data analyst": [
        {"weeks": "1–2",  "topic": "Excel & Google Sheets Fundamentals",
         "resources": ["Microsoft Excel Training (free)", "Google Sheets for Beginners"]},
        {"weeks": "3–4",  "topic": "SQL – Basics to Intermediate",
         "resources": ["Mode SQL Tutorial", "SQLZoo", "W3Schools SQL"]},
        {"weeks": "5–6",  "topic": "Python for Data Analysis (Pandas, NumPy)",
         "resources": ["Kaggle Python Course", "Real Python"]},
        {"weeks": "7–8",  "topic": "Data Visualization (Matplotlib, Seaborn)",
         "resources": ["Matplotlib Documentation", "Seaborn Tutorial"]},
        {"weeks": "9–10", "topic": "Power BI or Tableau",
         "resources": ["Power BI Learning Path (Microsoft Docs)", "Tableau Public Tutorials"]},
        {"weeks": "11–12", "topic": "Statistics & Probability",
         "resources": ["Khan Academy Statistics", "StatQuest YouTube"]},
        {"weeks": "13–16", "topic": "Capstone Project + Portfolio",
         "resources": ["Kaggle datasets", "GitHub portfolio"]},
    ],
    "data scientist": [
        {"weeks": "1–2",  "topic": "Python Fundamentals",
         "resources": ["Automate the Boring Stuff with Python", "Python.org tutorials"]},
        {"weeks": "3–4",  "topic": "Statistics & Probability",
         "resources": ["StatQuest YouTube", "Khan Academy"]},
        {"weeks": "5–6",  "topic": "Pandas & NumPy",
         "resources": ["Kaggle Pandas Course", "NumPy quickstart"]},
        {"weeks": "7–8",  "topic": "Machine Learning with Scikit-learn",
         "resources": ["Scikit-learn documentation", "Hands-On ML (Aurélien Géron)"]},
        {"weeks": "9–10", "topic": "Deep Learning – TensorFlow / PyTorch",
         "resources": ["Deep Learning Specialization (Coursera)", "fast.ai"]},
        {"weeks": "11–12", "topic": "NLP & Computer Vision basics",
         "resources": ["HuggingFace NLP Course", "CS231n Stanford"]},
        {"weeks": "13–16", "topic": "End-to-end ML project + deployment",
         "resources": ["MLflow docs", "Flask/FastAPI deployment guide"]},
    ],
    "web developer": [
        {"weeks": "1–2",  "topic": "HTML5 & CSS3 Fundamentals",
         "resources": ["MDN Web Docs", "freeCodeCamp HTML/CSS"]},
        {"weeks": "3–4",  "topic": "JavaScript Essentials",
         "resources": ["javascript.info", "freeCodeCamp JS"]},
        {"weeks": "5–6",  "topic": "React.js",
         "resources": ["React Official Docs", "Scrimba React Course"]},
        {"weeks": "7–8",  "topic": "Node.js & Express.js",
         "resources": ["Node.js Documentation", "The Odin Project Node"]},
        {"weeks": "9–10", "topic": "SQL & Database Basics",
         "resources": ["PostgreSQL Tutorial", "Mode SQL Tutorial"]},
        {"weeks": "11–12", "topic": "Git, GitHub & Deployment",
         "resources": ["Pro Git Book", "Netlify / Vercel guides"]},
        {"weeks": "13–16", "topic": "Full Portfolio Project",
         "resources": ["GitHub Pages", "Personal project ideas"]},
    ],
}

# Fall back to generic roadmap if no role-specific one exists
GENERIC_ROADMAP = [
    {"weeks": "1–4",  "topic": "Core Language & Fundamentals"},
    {"weeks": "5–8",  "topic": "Domain-Specific Frameworks & Tools"},
    {"weeks": "9–12", "topic": "Database & Backend Skills"},
    {"weeks": "13–16", "topic": "Project Portfolio & Interview Prep"},
]

# ── Education tier weights for ATS ───────────────────────────────────────────

EDUCATION_WEIGHTS = {
    "phd": 100,
    "doctorate": 100,
    "m.tech": 90,
    "mtech": 90,
    "m.e.": 90,
    "mba": 85,
    "mca": 85,
    "m.sc": 85,
    "msc": 85,
    "m.sc.": 85,
    "m.com": 80,
    "mcom": 80,
    "b.tech": 75,
    "btech": 75,
    "b.e.": 75,
    "be": 75,
    "bca": 70,
    "b.sc": 70,
    "bsc": 70,
    "b.com": 65,
    "bcom": 65,
    "ba": 60,
    "diploma": 50,
    "12th": 30,
    "hsc": 30,
    "10th": 20,
    "ssc": 20,
}

# ── Demonstration job listings (clearly labelled) ─────────────────────────────

DEMO_JOBS = [
    {
        "title": "Data Analyst",
        "company": "Demo Corp [Sample Listing]",
        "location": "Bangalore / Remote",
        "salary_range": "₹4–8 LPA",
        "experience": "1–3 years",
        "required_skills": ["sql", "python", "excel", "power bi", "data visualization"],
        "category": "data",
        "link": "#demo",
    },
    {
        "title": "Python Developer",
        "company": "TechSample Pvt. Ltd. [Sample Listing]",
        "location": "Pune / Hybrid",
        "salary_range": "₹5–12 LPA",
        "experience": "1–3 years",
        "required_skills": ["python", "django", "rest api", "postgresql", "git"],
        "category": "development",
        "link": "#demo",
    },
    {
        "title": "Machine Learning Engineer",
        "company": "AI Ventures [Sample Listing]",
        "location": "Hyderabad / Remote",
        "salary_range": "₹8–20 LPA",
        "experience": "2–5 years",
        "required_skills": [
            "python", "machine learning", "deep learning", "tensorflow", "mlops", "docker",
        ],
        "category": "ml",
        "link": "#demo",
    },
    {
        "title": "Full Stack Developer",
        "company": "WebStartup [Sample Listing]",
        "location": "Mumbai",
        "salary_range": "₹5–15 LPA",
        "experience": "2–4 years",
        "required_skills": ["react", "node.js", "javascript", "mongodb", "rest api", "git"],
        "category": "development",
        "link": "#demo",
    },
    {
        "title": "Business Analyst",
        "company": "ConsultCo [Sample Listing]",
        "location": "Delhi / Remote",
        "salary_range": "₹4–10 LPA",
        "experience": "1–4 years",
        "required_skills": ["sql", "excel", "power bi", "requirements gathering", "agile"],
        "category": "analysis",
        "link": "#demo",
    },
    {
        "title": "Database Administrator",
        "company": "DataBase Inc. [Sample Listing]",
        "location": "Chennai",
        "salary_range": "₹4–12 LPA",
        "experience": "2–5 years",
        "required_skills": [
            "mysql", "postgresql", "sql", "database design", "performance tuning",
        ],
        "category": "database",
        "link": "#demo",
    },
    {
        "title": "AI/NLP Engineer",
        "company": "GenAI Labs [Sample Listing]",
        "location": "Remote",
        "salary_range": "₹10–25 LPA",
        "experience": "3–6 years",
        "required_skills": [
            "python", "nlp", "transformers", "pytorch", "langchain", "rest api",
        ],
        "category": "ml",
        "link": "#demo",
    },
    {
        "title": "DevOps Engineer",
        "company": "CloudOps [Sample Listing]",
        "location": "Bangalore",
        "salary_range": "₹6–18 LPA",
        "experience": "2–5 years",
        "required_skills": ["docker", "kubernetes", "aws", "ci/cd", "linux", "terraform"],
        "category": "devops",
        "link": "#demo",
    },
]
