"""Idempotently seed interconnected demo records into a local SQLite database."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import (
    HackathonParticipationMode,
    HackathonStatus,
    HackathonVisibility,
    CareerGuidanceStatus,
    CareerGuidanceTopic,
    MembershipRole,
    MentorshipStatus,
    NotificationType,
    OpportunityStatus,
    OpportunityType,
    ProjectStatus,
    ProjectVisibility,
    RoomVisibility,
    SubmissionStatus,
    TaskDifficulty,
    TaskStatus,
    TeamMembershipRole,
    TeamMembershipStatus,
    TeamStatus,
    TeamVisibility,
    StudentPortfolioRecordType,
    UserRole,
)
from app.db.session import create_db_engine
from app.models import (
    AlumniProfile,
    CareerGuidance,
    Hackathon,
    HackathonEligibleRole,
    Interest,
    MentorshipRequest,
    Notification,
    Opportunity,
    Project,
    Resource,
    RoomMembership,
    Skill,
    StudentProfile,
    StudentPortfolioRecord,
    StudentReminder,
    Submission,
    Task,
    TeacherProfile,
    Team,
    TeamMembership,
    TechnicalRoom,
    User,
    UserInterest,
    UserSkill,
)
from app.models.resource import resource_skills
from app.security.passwords import hash_password, verify_password


PASSWORDS = {
    UserRole.STUDENT: "T2SDemo-Student-2026!",
    UserRole.TEACHER: "T2SDemo-Teacher-2026!",
    UserRole.ALUMNI: "T2SDemo-Alumni-2026!",
}

SKILLS = (
    "Python", "SQL", "Statistics", "Machine Learning", "Deep Learning", "PyTorch",
    "TensorFlow", "Data Visualization", "Figma", "UI/UX Design", "React", "TypeScript",
    "JavaScript", "HTML", "CSS", "Git", "FastAPI", "REST API Design", "PostgreSQL",
    "Pandas", "NumPy", "scikit-learn", "Data Cleaning", "Data Storytelling", "A/B Testing",
    "Linear Algebra", "Probability", "Natural Language Processing", "Computer Vision",
    "Model Evaluation", "MLOps", "Docker", "Unit Testing", "Accessibility",
    "User Research", "Prototyping", "Wireframing", "Responsive Design",
    "Communication", "Agile Project Management", "Web Development",
)

BASE_STUDENTS = (
    {
        "name": "Jordan Student", "department": "Computer Science", "year": 3,
        "background": "Intermediate: Python and SQL coursework with a small exploratory data project.",
        "bio": "A third-year student interested in turning campus and public data into useful insights.",
        "goals": "Build statistical foundations, improve data storytelling, and prepare a portfolio for data analyst roles.",
        "interests": ("Data Science",),
        "skills": ("Python", "SQL", "Pandas", "Data Visualization"),
    },
    {
        "name": "Avery Chen", "department": "Computer Science", "year": 2,
        "background": "Beginner-to-intermediate: Python programming and introductory probability.",
        "bio": "Exploring supervised learning through small, well-documented experiments.",
        "goals": "Learn model evaluation, feature engineering, and reproducible machine-learning workflows.",
        "interests": ("Machine Learning", "Data Science"),
        "skills": ("Python", "Statistics", "scikit-learn", "Git"),
    },
    {
        "name": "Samira Rahman", "department": "Computer Engineering", "year": 4,
        "background": "Intermediate: Python, linear algebra, and introductory neural networks.",
        "bio": "Interested in responsible AI and practical applications of computer vision.",
        "goals": "Strengthen deep-learning fundamentals and learn to evaluate AI systems responsibly.",
        "interests": ("Artificial Intelligence", "Machine Learning"),
        "skills": ("Python", "Linear Algebra", "PyTorch", "Statistics"),
    },
    {
        "name": "Noah Williams", "department": "Software Engineering", "year": 3,
        "background": "Intermediate: JavaScript, Git, and REST API coursework with team projects.",
        "bio": "Enjoys building maintainable services and collaborating through code review.",
        "goals": "Improve backend design, automated testing, and deployment skills.",
        "interests": ("Software Engineering",),
        "skills": ("JavaScript", "TypeScript", "Git", "REST API Design"),
    },
    {
        "name": "Mina Patel", "department": "Information Systems", "year": 2,
        "background": "Beginner: Figma wireframes, usability exercises, and introductory HTML/CSS.",
        "bio": "Focused on accessible interfaces and understanding user needs before designing screens.",
        "goals": "Practice user research, prototyping, accessibility reviews, and usability testing.",
        "interests": ("UI/UX Design",),
        "skills": ("Figma", "UI/UX Design", "User Research", "Accessibility"),
    },
    {
        "name": "Ethan Brooks", "department": "Computer Science", "year": 3,
        "background": "Intermediate: React, TypeScript, responsive CSS, and basic API integration.",
        "bio": "Building small web applications and learning to make them robust and inclusive.",
        "goals": "Improve frontend testing, accessibility, and full-stack application design.",
        "interests": ("Web Development", "Software Engineering"),
        "skills": ("React", "TypeScript", "JavaScript", "CSS"),
    },
    {
        "name": "Lina Hassan", "department": "Applied Mathematics", "year": 4,
        "background": "Advanced mathematics with beginner-to-intermediate Python data analysis.",
        "bio": "Combines quantitative coursework with an interest in communicating evidence clearly.",
        "goals": "Apply probability and statistics to real datasets and build a visual analytics portfolio.",
        "interests": ("Data Science",),
        "skills": ("Statistics", "Probability", "Python", "Data Storytelling"),
    },
    {
        "name": "Mateo Silva", "department": "Computer Science", "year": 2,
        "background": "Beginner-to-intermediate: Python, NumPy, and introductory neural-network labs.",
        "bio": "Learning how to train, compare, and explain machine-learning models.",
        "goals": "Build practical deep-learning projects and understand model evaluation techniques.",
        "interests": ("Machine Learning", "Artificial Intelligence"),
        "skills": ("Python", "NumPy", "TensorFlow", "Model Evaluation"),
    },
    {
        "name": "Priya Nair", "department": "Data Science", "year": 3,
        "background": "Intermediate: Python, SQL, data cleaning, and supervised learning.",
        "bio": "Interested in reliable AI systems and the data work behind them.",
        "goals": "Learn NLP, experiment tracking, and transparent model evaluation.",
        "interests": ("Artificial Intelligence", "Data Science"),
        "skills": ("Python", "SQL", "Machine Learning", "Data Cleaning"),
    },
    {
        "name": "Kai Morgan", "department": "Software Engineering", "year": 4,
        "background": "Intermediate: React, FastAPI, relational databases, and collaborative delivery.",
        "bio": "Enjoys shipping useful products with clear interfaces and dependable APIs.",
        "goals": "Strengthen TypeScript, software testing, and practical product design skills.",
        "interests": ("Software Engineering", "Web Development"),
        "skills": ("React", "FastAPI", "PostgreSQL", "Unit Testing"),
    },
)

_CAREER_CLUSTERS = (
    ("Data Science", ("Python", "SQL", "Statistics", "Pandas", "Data Visualization")),
    ("Machine Learning", ("Python", "Statistics", "Machine Learning", "scikit-learn", "Model Evaluation")),
    ("Artificial Intelligence", ("Python", "Deep Learning", "PyTorch", "TensorFlow", "Linear Algebra")),
    ("Software Engineering", ("Python", "Git", "FastAPI", "REST API Design", "Unit Testing")),
    ("UI/UX Design", ("Figma", "UI/UX Design", "User Research", "Prototyping", "Accessibility")),
    ("Web Development", ("React", "TypeScript", "JavaScript", "CSS", "Responsive Design")),
)
_DEPARTMENTS = (
    "Computer Science",
    "Computer Engineering",
    "Software Engineering",
    "Information Systems",
    "Applied Mathematics",
    "Data Science",
    "Electrical Engineering",
    "Design and Human-Computer Interaction",
)


def _additional_students() -> tuple[dict[str, Any], ...]:
    records = []
    for index in range(len(BASE_STUDENTS), 100):
        interest, skills = _CAREER_CLUSTERS[index % len(_CAREER_CLUSTERS)]
        year = index % 4 + 1
        records.append({
            "name": f"Demo Student {index + 1:03d}",
            "department": _DEPARTMENTS[index % len(_DEPARTMENTS)],
            "year": year,
            "graduation_year": 2026 + max(0, 4 - year),
            "cgpa": round(2.4 + ((index * 17) % 16) / 10, 2),
            "background": (
                f"Synthetic demo learner at {year}-year level with introductory coursework "
                f"and practical exercises related to {interest}."
            ),
            "bio": f"Synthetic demo profile exploring {interest} through coursework and team projects.",
            "goals": f"Build practical experience in {interest} and prepare a verified portfolio.",
            "interests": (interest,),
            "skills": skills,
        })
    return tuple(records)


STUDENTS = (*BASE_STUDENTS, *_additional_students())

TEACHERS = (
    {
        "name": "Taylor Teacher", "department": "Computer Science",
        "designation": "Lecturer", "expertise": "Python, databases, data science, and software testing",
        "research": "Learning analytics and responsible use of AI in education",
    },
    {
        "name": "Morgan Lee", "department": "Design and Human-Computer Interaction",
        "designation": "Senior Instructor", "expertise": "User research, accessibility, Figma, and interaction design",
        "research": "Inclusive design methods and accessible learning technology",
    },
    {
        "name": "Ravi Das", "department": "Computer Engineering",
        "designation": "Assistant Professor", "expertise": "Machine learning, PyTorch, and computer vision",
        "research": "Robust machine learning and applied computer vision",
    },
)

ALUMNI = (
    {
        "name": "Alex Alumni", "program": "Computer Science", "year": 2021,
        "field": "Software Engineering", "title": "Senior Software Engineer",
        "company": "T2S Demo Alumni Network",
        "background": "Software engineering and early-stage product development.",
    },
    {
        "name": "Grace Kim", "program": "Data Science", "year": 2022,
        "field": "Data Analytics", "title": "Analytics Engineer",
        "company": "T2S Demo Alumni Network",
        "background": "Analytics engineering, SQL modeling, and dashboard development.",
    },
    {
        "name": "Omar Ali", "program": "Computer Engineering", "year": 2020,
        "field": "Machine Learning", "title": "Machine Learning Engineer",
        "company": "T2S Demo Alumni Network",
        "background": "Applied machine learning, model evaluation, and Python services.",
    },
    {
        "name": "Elena Garcia", "program": "Information Systems", "year": 2023,
        "field": "Product Design", "title": "UX Designer",
        "company": "T2S Demo Alumni Network",
        "background": "User research, accessible prototyping, and design systems.",
    },
    {
        "name": "Daniel Okafor", "program": "Software Engineering", "year": 2019,
        "field": "Web Development", "title": "Full-Stack Developer",
        "company": "T2S Demo Alumni Network",
        "background": "React, TypeScript, REST APIs, and cloud-based product delivery.",
    },
)

ALUMNI_SKILLS = (
    ("Python", "FastAPI", "Git", "REST API Design", "Unit Testing"),
    ("SQL", "Python", "Data Visualization", "Pandas", "PostgreSQL"),
    ("Python", "Machine Learning", "PyTorch", "Statistics", "Model Evaluation"),
    ("Figma", "UI/UX Design", "User Research", "Prototyping", "Accessibility"),
    ("React", "TypeScript", "JavaScript", "FastAPI", "REST API Design"),
)

RESOURCES = (
    ("Python Tutorial", "Official Python tutorial covering the language basics, data structures, modules, and errors.", "https://docs.python.org/3/tutorial/", "BEGINNER", ("Python",)),
    ("Automate the Boring Stuff with Python", "Practical, project-based introduction to Python scripting and automation.", "https://automatetheboringstuff.com/", "BEGINNER", ("Python",)),
    ("SQLBolt Interactive Lessons", "Interactive lessons and exercises for learning SQL queries and relational concepts.", "https://sqlbolt.com/", "BEGINNER", ("SQL", "PostgreSQL")),
    ("Khan Academy Statistics and Probability", "Guided lessons and practice covering descriptive statistics and probability.", "https://www.khanacademy.org/math/statistics-probability", "BEGINNER", ("Statistics", "Probability")),
    ("OpenIntro Statistics", "Open introductory statistics textbook and supporting learning materials.", "https://www.openintro.org/book/os/", "INTERMEDIATE", ("Statistics", "Probability")),
    ("scikit-learn Tutorials", "Official examples and tutorials for classical machine learning with scikit-learn.", "https://scikit-learn.org/stable/tutorial/index.html", "INTERMEDIATE", ("Machine Learning", "scikit-learn", "Model Evaluation")),
    ("Google Machine Learning Crash Course", "Practical introduction to machine-learning concepts, exercises, and evaluation.", "https://developers.google.com/machine-learning/crash-course", "BEGINNER", ("Machine Learning", "Statistics")),
    ("Practical Deep Learning for Coders", "Free course using hands-on projects to teach deep learning and model development.", "https://course.fast.ai/", "INTERMEDIATE", ("Deep Learning", "PyTorch", "Machine Learning")),
    ("PyTorch Tutorials", "Official tutorials for tensors, model building, training, and deployment with PyTorch.", "https://pytorch.org/tutorials/", "INTERMEDIATE", ("PyTorch", "Deep Learning")),
    ("TensorFlow Tutorials", "Official notebook-based tutorials covering TensorFlow workflows and neural networks.", "https://www.tensorflow.org/tutorials", "INTERMEDIATE", ("TensorFlow", "Deep Learning")),
    ("Keras Developer Guides", "Official guides to model construction, training, preprocessing, and deployment with Keras.", "https://keras.io/guides/", "INTERMEDIATE", ("TensorFlow", "Deep Learning")),
    ("Pandas Getting Started", "Official introductions to loading, cleaning, transforming, and analyzing tabular data.", "https://pandas.pydata.org/docs/getting_started/index.html", "BEGINNER", ("Python", "Pandas", "Data Cleaning")),
    ("NumPy Absolute Beginners", "Official introduction to NumPy arrays and core numerical computing operations.", "https://numpy.org/doc/stable/user/absolute_beginners.html", "BEGINNER", ("Python", "NumPy", "Linear Algebra")),
    ("Matplotlib Tutorials", "Official tutorials for creating and customizing visualizations with Matplotlib.", "https://matplotlib.org/stable/tutorials/index.html", "BEGINNER", ("Python", "Data Visualization")),
    ("Seaborn Tutorial", "Statistical data visualization guide with examples using Seaborn and pandas.", "https://seaborn.pydata.org/tutorial.html", "INTERMEDIATE", ("Python", "Statistics", "Data Visualization")),
    ("Plotly Python Documentation", "Official examples and reference for interactive charts and dashboards in Python.", "https://plotly.com/python/", "INTERMEDIATE", ("Python", "Data Visualization")),
    ("Jupyter Try", "Browser-based Jupyter environment for exploring notebooks and computational workflows.", "https://jupyter.org/try", "BEGINNER", ("Python", "Data Visualization")),
    ("Figma: Get Started", "Figma Help Center onboarding material for files, design basics, and collaboration.", "https://help.figma.com/hc/en-us/categories/360002051613-Get-started", "BEGINNER", ("Figma", "UI/UX Design", "Prototyping")),
    ("10 Usability Heuristics for User Interface Design", "Nielsen Norman Group overview of established usability heuristics and their application.", "https://www.nngroup.com/articles/ten-usability-heuristics/", "INTERMEDIATE", ("UI/UX Design", "User Research")),
    ("Interaction Design Foundation: UX Design", "Introductory UX design learning material covering user-centered design concepts.", "https://www.interaction-design.org/literature/topics/ux-design", "BEGINNER", ("UI/UX Design", "User Research", "Wireframing")),
    ("Material Design Guidelines", "Design system guidance for accessible, consistent interfaces and interaction patterns.", "https://m3.material.io/", "INTERMEDIATE", ("UI/UX Design", "Accessibility", "Responsive Design")),
    ("React Learn", "Official React learning path covering components, state, events, and application structure.", "https://react.dev/learn", "BEGINNER", ("React", "JavaScript")),
    ("TypeScript Handbook", "Official handbook introducing TypeScript types and its JavaScript tooling.", "https://www.typescriptlang.org/docs/handbook/intro.html", "BEGINNER", ("TypeScript", "JavaScript")),
    ("MDN: HTML", "MDN guide to semantic HTML and the structure of accessible web documents.", "https://developer.mozilla.org/en-US/docs/Learn/HTML", "BEGINNER", ("HTML", "Accessibility")),
    ("MDN: CSS", "MDN learning path for styling, layout, responsive design, and CSS fundamentals.", "https://developer.mozilla.org/en-US/docs/Learn/CSS", "BEGINNER", ("CSS", "Responsive Design")),
    ("MDN: JavaScript", "MDN learning materials for JavaScript language fundamentals and browser programming.", "https://developer.mozilla.org/en-US/docs/Learn/JavaScript", "BEGINNER", ("JavaScript", "Web Development")),
    ("Pro Git Book", "Free online book explaining Git fundamentals, branching, collaboration, and workflows.", "https://git-scm.com/book/en/v2", "BEGINNER", ("Git", "Agile Project Management")),
    ("FastAPI Tutorial", "Official step-by-step guide to building typed Python APIs with FastAPI.", "https://fastapi.tiangolo.com/tutorial/", "INTERMEDIATE", ("Python", "FastAPI", "REST API Design")),
    ("GitHub Skills", "Interactive, repository-based courses for GitHub collaboration and developer workflows.", "https://skills.github.com/", "BEGINNER", ("Git", "Agile Project Management")),
    ("The Odin Project: Full Stack JavaScript", "Open curriculum with practical projects in JavaScript and full-stack web development.", "https://www.theodinproject.com/paths/full-stack-javascript", "INTERMEDIATE", ("JavaScript", "React", "Web Development")),
)

ROOMS = (
    ("demo-data-science-lab", "[DEMO] Data Science Lab", "Data Science", "Explore, analyze, and communicate insights from real datasets."),
    ("demo-machine-learning-lab", "[DEMO] Machine Learning Lab", "Machine Learning", "Practice model development, evaluation, and responsible AI workflows."),
    ("demo-software-engineering-room", "[DEMO] Software Engineering Studio", "Software Engineering", "Build dependable software through APIs, testing, and collaboration."),
    ("demo-design-studio", "[DEMO] Product Design Studio", "UI/UX Design", "Explore accessible user research, interface design, and prototyping."),
    ("demo-web-development-room", "[DEMO] Web Development Lab", "Web Development", "Develop responsive, typed, and accessible web applications."),
)

TASK_GROUPS = (
    (
        ("[DEMO] Profile a public dataset", "Python and Data Cleaning", TaskDifficulty.BEGINNER),
        ("[DEMO] Write exploratory SQL queries", "SQL and PostgreSQL", TaskDifficulty.BEGINNER),
        ("[DEMO] Summarize distributions and outliers", "Statistics and Probability", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Build a data visualization dashboard", "Pandas and Data Visualization", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Compare two analysis approaches", "Statistics and A/B Testing", TaskDifficulty.ADVANCED),
        ("[DEMO] Present an evidence-based data story", "Data Visualization and Data Storytelling", TaskDifficulty.INTERMEDIATE),
    ),
    (
        ("[DEMO] Establish a machine-learning baseline", "Python and scikit-learn", TaskDifficulty.BEGINNER),
        ("[DEMO] Engineer and document model features", "Pandas and Machine Learning", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Evaluate a model with cross-validation", "Statistics and Model Evaluation", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Train a small neural network", "Deep Learning and TensorFlow", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Build an image classifier tutorial", "PyTorch and Computer Vision", TaskDifficulty.ADVANCED),
        ("[DEMO] Write a transparent model card", "Model Evaluation and Communication", TaskDifficulty.INTERMEDIATE),
    ),
    (
        ("[DEMO] Design a typed REST endpoint", "Python and FastAPI", TaskDifficulty.BEGINNER),
        ("[DEMO] Model a relational data workflow", "SQL and PostgreSQL", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Add unit tests to a service", "Python and Unit Testing", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Review an API for error handling", "REST API Design and Unit Testing", TaskDifficulty.ADVANCED),
        ("[DEMO] Containerize a development service", "Docker and Git", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Plan a small iterative delivery", "Git and Agile Project Management", TaskDifficulty.BEGINNER),
    ),
    (
        ("[DEMO] Map a student onboarding journey", "User Research and UI/UX Design", TaskDifficulty.BEGINNER),
        ("[DEMO] Conduct a lightweight usability review", "UI/UX Design and Accessibility", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Create a low-fidelity wireflow", "Figma and Wireframing", TaskDifficulty.BEGINNER),
        ("[DEMO] Prototype an accessible dashboard", "Figma and Prototyping", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Plan a usability test", "User Research and Communication", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Audit keyboard navigation and contrast", "Accessibility and UI/UX Design", TaskDifficulty.ADVANCED),
    ),
    (
        ("[DEMO] Build a reusable React component", "React and JavaScript", TaskDifficulty.BEGINNER),
        ("[DEMO] Add safe types to a form", "TypeScript and React", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Create a responsive page layout", "HTML, CSS, and Responsive Design", TaskDifficulty.BEGINNER),
        ("[DEMO] Connect a page to a REST API", "React and REST API Design", TaskDifficulty.INTERMEDIATE),
        ("[DEMO] Test an accessible interactive flow", "Unit Testing and Accessibility", TaskDifficulty.ADVANCED),
        ("[DEMO] Document a web project handoff", "Git and Communication", TaskDifficulty.BEGINNER),
    ),
)

TEAM_DATA = (
    ("[DEMO] Insight Explorers", "Analyze civic and campus datasets and communicate findings.", ("Python", "SQL", "Data Visualization")),
    ("[DEMO] Responsible AI Builders", "Prototype transparent and carefully evaluated machine-learning workflows.", ("Machine Learning", "PyTorch", "Statistics")),
    ("[DEMO] Reliable Software Crew", "Build dependable APIs and collaborative software projects.", ("FastAPI", "TypeScript", "Unit Testing")),
    ("[DEMO] Inclusive Product Designers", "Design and evaluate accessible digital experiences.", ("Figma", "User Research", "Accessibility")),
    ("[DEMO] Open Web Studio", "Create responsive web applications with clear interfaces and maintainable code.", ("React", "TypeScript", "Responsive Design")),
)

PROJECT_DATA = (
    ("Campus Data Observatory", "A student-facing view of anonymized campus activity and learning trends."),
    ("Neighborhood Air Quality Explorer", "A public-data dashboard for exploring local air-quality measurements."),
    ("Open Data Storybook", "A collection of reproducible analyses with accessible data narratives."),
    ("Fair Course Recommender", "A transparent prototype for exploring course recommendation trade-offs."),
    ("Wildlife Image Classifier", "A learning prototype for classifying wildlife images and documenting model limits."),
    ("Responsible Text Classifier", "An evaluation-focused text classification project with clear dataset documentation."),
    ("Study Group API", "A small service for organizing study groups and sharing project updates."),
    ("Campus Event Service", "An API-backed event directory with tests and clear data contracts."),
    ("Open Source Issue Triage", "A workflow prototype for categorizing and tracking contribution opportunities."),
    ("Accessible Study Planner", "A usability-tested planner concept for students with varied access needs."),
    ("Library Wayfinding Prototype", "A prototype for helping students discover quiet study areas."),
    ("Inclusive Course Catalogue", "A searchable, accessible course discovery experience."),
    ("Student Portfolio Starter", "A reusable portfolio interface with responsive components."),
    ("Community Resource Finder", "A web application for finding community learning resources."),
    ("Open Learning Notebook Hub", "A web interface for browsing reproducible notebooks and learning notes."),
)

OPPORTUNITIES = (
    ("Data Analyst Internship", OpportunityType.INTERNSHIP, "T2S Demo Data Lab", "Remote", ("Python", "SQL", "Statistics")),
    ("Junior Data Analyst Internship", OpportunityType.INTERNSHIP, "T2S Demo Insights Studio", "Hybrid", ("SQL", "Data Visualization", "Data Storytelling")),
    ("Product Analytics Internship", OpportunityType.INTERNSHIP, "T2S Demo Product Lab", "Remote", ("SQL", "Statistics", "A/B Testing")),
    ("Research Data Internship", OpportunityType.INTERNSHIP, "T2S Demo Research Office", "Hybrid", ("Python", "Pandas", "Data Cleaning")),
    ("Business Intelligence Internship", OpportunityType.INTERNSHIP, "T2S Demo Analytics Group", "Remote", ("SQL", "PostgreSQL", "Data Visualization")),
    ("ML Research Internship", OpportunityType.RESEARCH, "T2S Demo AI Lab", "Remote", ("Python", "Machine Learning", "Model Evaluation")),
    ("Computer Vision Research Internship", OpportunityType.RESEARCH, "T2S Demo Vision Group", "Hybrid", ("PyTorch", "Computer Vision", "Statistics")),
    ("NLP Research Internship", OpportunityType.RESEARCH, "T2S Demo Language Lab", "Remote", ("Python", "Natural Language Processing", "Deep Learning")),
    ("Responsible AI Research Internship", OpportunityType.RESEARCH, "T2S Demo Responsible AI Center", "Hybrid", ("Machine Learning", "Statistics", "Communication")),
    ("Deep Learning Research Internship", OpportunityType.RESEARCH, "T2S Demo Neural Systems Lab", "Remote", ("TensorFlow", "PyTorch", "Linear Algebra")),
    ("Software Engineering Internship", OpportunityType.INTERNSHIP, "T2S Demo Engineering Studio", "Remote", ("Python", "Git", "Unit Testing")),
    ("Backend Engineering Internship", OpportunityType.INTERNSHIP, "T2S Demo API Studio", "Hybrid", ("FastAPI", "SQL", "REST API Design")),
    ("Frontend Engineering Internship", OpportunityType.INTERNSHIP, "T2S Demo Web Studio", "Remote", ("React", "TypeScript", "Accessibility")),
    ("Full-Stack Software Internship", OpportunityType.INTERNSHIP, "T2S Demo Application Lab", "Hybrid", ("React", "FastAPI", "PostgreSQL")),
    ("UI/UX Design Internship", OpportunityType.INTERNSHIP, "T2S Demo Product Design Lab", "Remote", ("Figma", "UI/UX Design", "User Research")),
    ("Accessibility Design Internship", OpportunityType.INTERNSHIP, "T2S Demo Inclusive Design Group", "Hybrid", ("Accessibility", "Figma", "Communication")),
    ("Product Research Internship", OpportunityType.INTERNSHIP, "T2S Demo Human-Centered Lab", "Remote", ("User Research", "A/B Testing", "Data Storytelling")),
    ("Research Assistant: Learning Analytics", OpportunityType.RESEARCH, "T2S Demo Learning Lab", "Hybrid", ("Python", "Statistics", "Data Visualization")),
    ("Research Assistant: Accessible Technology", OpportunityType.RESEARCH, "T2S Demo Accessibility Lab", "Remote", ("Accessibility", "UI/UX Design", "User Research")),
    ("Research Assistant: Applied Machine Learning", OpportunityType.RESEARCH, "T2S Demo Applied AI Group", "Hybrid", ("Machine Learning", "Python", "Model Evaluation")),
)

HACKATHONS = (
    ("demo-ai-for-accessibility", "[DEMO] AI for Accessibility Sprint", "OPEN", "BOTH", ("Python", "Accessibility", "UI/UX Design")),
    ("demo-campus-data-challenge", "[DEMO] Campus Data Challenge", "OPEN", "TEAM", ("SQL", "Statistics", "Data Visualization")),
    ("demo-open-source-learning", "[DEMO] Open Source for Learning Weekend", "PUBLISHED", "TEAM", ("Git", "React", "Communication")),
    ("demo-sustainable-cities-ml", "[DEMO] Sustainable Cities ML Sprint", "OPEN", "BOTH", ("Machine Learning", "Python", "Data Storytelling")),
    ("demo-human-centered-design", "[DEMO] Human-Centered Design Jam", "COMPLETED", "TEAM", ("Figma", "User Research", "Prototyping")),
)


def _email(role: UserRole, index: int) -> str:
    prefix = role.value.lower()
    return (
        f"{prefix}.demo@example.com"
        if index == 0
        else f"{prefix}.{index + 1:02d}.demo@example.com"
    )


def _get_or_create(
    db: Session,
    model: type[Any],
    lookup: dict[str, Any],
    values: dict[str, Any],
    counts: Counter[str],
    category: str,
    *,
    update_existing: bool = False,
    fill_missing: bool = False,
) -> Any:
    item = db.scalar(select(model).filter_by(**lookup))
    if item is None:
        item = model(**lookup, **values)
        db.add(item)
        db.flush()
        counts[category] += 1
        return item
    if update_existing:
        for key, value in values.items():
            setattr(item, key, value)
    elif fill_missing:
        for key, value in values.items():
            if getattr(item, key) is None:
                setattr(item, key, value)
    return item


def _ensure_profile(
    db: Session,
    model: type[Any],
    user_id: Any,
    values: dict[str, Any],
    counts: Counter[str],
    category: str,
) -> None:
    profile = _get_or_create(
        db, model, {"user_id": user_id}, values, counts, category, fill_missing=True
    )
    if isinstance(profile, StudentProfile):
        profile.skills_discoverable = True
        profile.leaderboard_visible = True


def _ensure_user_skills(
    db: Session, user: User, names: tuple[str, ...], skill_map: dict[str, Skill],
    counts: Counter[str],
) -> None:
    for name in names:
        skill = skill_map[name]
        link = db.get(UserSkill, (user.id, skill.id))
        if link is None:
            db.add(UserSkill(user_id=user.id, skill_id=skill.id))
            counts["user_skills"] += 1


def _ensure_user_interests(
    db: Session, user: User, names: tuple[str, ...],
    interest_map: dict[str, Interest], counts: Counter[str],
) -> None:
    for name in names:
        interest = interest_map[name]
        link = db.get(UserInterest, (user.id, interest.id))
        if link is None:
            db.add(UserInterest(user_id=user.id, interest_id=interest.id))
            counts["user_interests"] += 1


def _seed(db: Session, now: datetime) -> Counter[str]:
    counts: Counter[str] = Counter()
    accounts: dict[UserRole, list[User]] = {
        UserRole.STUDENT: [],
        UserRole.TEACHER: [],
        UserRole.ALUMNI: [],
    }

    account_rows = (
        (UserRole.STUDENT, STUDENTS),
        (UserRole.TEACHER, TEACHERS),
        (UserRole.ALUMNI, ALUMNI),
    )
    for role, records in account_rows:
        password = PASSWORDS[role]
        for index, record in enumerate(records):
            email = _email(role, index)
            user = db.scalar(select(User).where(User.email == email))
            if user is not None and user.role != role:
                raise RuntimeError(f"Demo email {email} already belongs to a different role.")
            if user is None:
                user = User(
                    email=email,
                    full_name=record["name"],
                    password_hash=hash_password(password),
                    role=role,
                    is_active=True,
                    is_verified=True,
                )
                db.add(user)
                db.flush()
                counts["users"] += 1
            else:
                user.full_name = record["name"]
                user.is_active = True
                user.is_verified = True
                if not verify_password(password, user.password_hash):
                    user.password_hash = hash_password(password)
            accounts[role].append(user)

            if role == UserRole.STUDENT:
                _ensure_profile(db, StudentProfile, user.id, {
                    "department": record["department"],
                    "academic_year": record["year"],
                    "graduation_year": record.get(
                        "graduation_year",
                        now.year + max(0, 4 - record["year"]),
                    ),
                    "cgpa": record.get(
                        "cgpa",
                        round(3.0 + ((index * 7) % 11) / 10, 2),
                    ),
                    "semester": "Fall",
                    "technical_background": record["background"],
                    "bio": record["bio"],
                    "learning_goals": record["goals"],
                    "skills_discoverable": True,
                    "education_public": True,
                    "skills_public": True,
                    "projects_public": True,
                    "records_public": True,
                }, counts, "student_profiles")
            elif role == UserRole.TEACHER:
                _ensure_profile(db, TeacherProfile, user.id, {
                    "department": record["department"],
                    "designation": record["designation"],
                    "introduction": f"Demo teaching profile for {record['name']}.",
                    "areas_of_expertise": record["expertise"],
                    "research_interests": record["research"],
                    "mentorship_interests": "Student projects, research preparation, and career development.",
                }, counts, "teacher_profiles")
            else:
                _ensure_profile(db, AlumniProfile, user.id, {
                    "graduation_year": record["year"],
                    "graduation_program": record["program"],
                    "professional_background": record["background"],
                    "current_professional_field": record["field"],
                    "job_title": record["title"],
                    "company": record["company"],
                    "bio": f"Demo alumni profile for {record['name']}; available to share career guidance.",
                    "mentorship_available": True,
                }, counts, "alumni_profiles")

    skill_map: dict[str, Skill] = {}
    for name in SKILLS:
        normalized = name.casefold()
        skill_map[name] = _get_or_create(
            db, Skill, {"normalized_name": normalized}, {"name": name},
            counts, "skills",
        )

    interest_names = sorted({
        name for student in STUDENTS for name in student["interests"]
    })
    interest_map = {
        name: _get_or_create(
            db, Interest, {"normalized_name": name.casefold()}, {"name": name},
            counts, "interests",
        )
        for name in interest_names
    }
    for user, data in zip(accounts[UserRole.STUDENT], STUDENTS):
        _ensure_user_skills(db, user, data["skills"], skill_map, counts)
        _ensure_user_interests(db, user, data["interests"], interest_map, counts)
    for user, skills in zip(accounts[UserRole.ALUMNI], ALUMNI_SKILLS):
        _ensure_user_skills(db, user, skills, skill_map, counts)

    rooms: list[TechnicalRoom] = []
    teachers = accounts[UserRole.TEACHER]
    students = accounts[UserRole.STUDENT]
    for index, (slug, name, topic, description) in enumerate(ROOMS):
        room = _get_or_create(
            db, TechnicalRoom, {"slug": slug}, {
                "owner_id": teachers[index % len(teachers)].id,
                "name": name,
                "description": description,
                "topic": topic,
                "visibility": RoomVisibility.PUBLIC,
                "is_archived": False,
            }, counts, "technical_rooms", update_existing=True,
        )
        rooms.append(room)
        for student in students:
            membership = db.scalar(select(RoomMembership).where(
                RoomMembership.room_id == room.id,
                RoomMembership.user_id == student.id,
            ))
            if membership is None:
                db.add(RoomMembership(
                    room_id=room.id,
                    user_id=student.id,
                    role=MembershipRole.MEMBER,
                    is_active=True,
                ))
                counts["room_memberships"] += 1
            elif not membership.is_active:
                membership.is_active = True

    teams: list[Team] = []
    for index, (name, description, required_skills) in enumerate(TEAM_DATA):
        owner = students[index]
        team = _get_or_create(
            db, Team, {"owner_id": owner.id, "name": name}, {
                "description": description,
                "visibility": TeamVisibility.PUBLIC,
                "status": TeamStatus.ACTIVE,
            }, counts, "teams", update_existing=True,
        )
        teams.append(team)
        members = (owner, students[index + 5], teachers[index % len(teachers)])
        for member_index, member in enumerate(members):
            membership = db.scalar(select(TeamMembership).where(
                TeamMembership.team_id == team.id,
                TeamMembership.user_id == member.id,
            ))
            role = TeamMembershipRole.OWNER if member_index == 0 else TeamMembershipRole.MEMBER
            if membership is None:
                db.add(TeamMembership(
                    team_id=team.id,
                    user_id=member.id,
                    role=role,
                    status=TeamMembershipStatus.ACTIVE,
                ))
                counts["team_memberships"] += 1
            elif membership.status != TeamMembershipStatus.ACTIVE:
                membership.status = TeamMembershipStatus.ACTIVE
                membership.ended_at = None

    for index, (title, description) in enumerate(PROJECT_DATA):
        team_index = index // 3
        owner = students[team_index]
        required = TEAM_DATA[team_index][2]
        _get_or_create(
            db, Project, {"owner_id": owner.id, "title": title}, {
                "team_id": teams[team_index].id,
                "description": description,
                "objectives": "\n".join(required),
                "project_type": ("Research" if team_index in (0, 1) else "Application"),
                "visibility": ProjectVisibility.PUBLIC,
                "status": ProjectStatus.ACTIVE,
            }, counts, "projects", update_existing=True,
        )

    for index, (student, record) in enumerate(zip(students, STUDENTS)):
        interest = record["interests"][0]
        _get_or_create(
            db, Project, {
                "owner_id": student.id,
                "title": f"[DEMO] Portfolio project {index + 1:03d}",
            }, {
                "description": (
                    f"Synthetic student project demonstrating learning and exploration in {interest}. "
                    "This record is demo data, not a claim about a real student's work."
                ),
                "objectives": f"Practice {', '.join(record['skills'][:3])} through a scoped {interest} example.",
                "project_type": interest,
                "visibility": ProjectVisibility.PUBLIC,
                "status": ProjectStatus.ACTIVE,
            }, counts, "projects",
        )

        portfolio_items = (
            (
                StudentPortfolioRecordType.ACHIEVEMENT,
                f"[DEMO] {interest} project showcase",
                "Synthetic demo achievement for leaderboard and profile testing.",
                "T2S Demo Portfolio",
                "COMPLETED",
                index % 120 + 10,
            ),
            (
                StudentPortfolioRecordType.ACHIEVEMENT,
                f"[DEMO] Collaborative learning milestone",
                "Synthetic demo achievement for collaborative learning activity.",
                "T2S Demo Learning Lab",
                "COMPLETED",
                index % 100 + 20,
            ),
            (
                StudentPortfolioRecordType.COURSE,
                f"[DEMO] Foundations of {interest}",
                f"Synthetic demo course record related to {interest}.",
                "T2S Demo Curriculum",
                "COMPLETED",
                index % 150 + 30,
            ),
            (
                StudentPortfolioRecordType.COURSE,
                f"[DEMO] Practical {record['skills'][0]}",
                f"Synthetic demo course record exploring {record['skills'][0]}.",
                "T2S Demo Curriculum",
                "COMPLETED",
                index % 130 + 40,
            ),
            (
                StudentPortfolioRecordType.COURSE,
                f"[DEMO] Responsible project practice",
                "Synthetic demo learning record for project planning and reflection.",
                "T2S Demo Curriculum",
                "IN_PROGRESS",
                index % 90 + 5,
            ),
            (
                StudentPortfolioRecordType.ACTIVITY,
                f"[DEMO] Weekly {interest} study session",
                "Synthetic demo activity for study-planning and leaderboard testing.",
                "T2S Demo Activity",
                "COMPLETED",
                index % 30 + 1,
            ),
            (
                StudentPortfolioRecordType.ACTIVITY,
                f"[DEMO] Skills practice reflection",
                "Synthetic demo activity recording a short skills reflection.",
                "T2S Demo Activity",
                "COMPLETED",
                index % 45 + 2,
            ),
            (
                StudentPortfolioRecordType.ACTIVITY,
                f"[DEMO] Peer feedback workshop",
                "Synthetic demo activity representing peer feedback participation.",
                "T2S Demo Activity",
                "COMPLETED",
                index % 60 + 3,
            ),
        )
        for record_type, title, description, source, status_value, days_ago in portfolio_items:
            count_key = {
                StudentPortfolioRecordType.ACHIEVEMENT: "student_achievements",
                StudentPortfolioRecordType.COURSE: "student_courses",
                StudentPortfolioRecordType.ACTIVITY: "student_activities",
            }[record_type]
            _get_or_create(
                db,
                StudentPortfolioRecord,
                {"user_id": student.id, "record_type": record_type, "title": title},
                {
                    "description": description,
                    "source": source,
                    "status": status_value,
                    "occurred_at": now - timedelta(days=days_ago),
                },
                counts,
                count_key,
            )

    tasks: list[Task] = []
    for room_index, task_group in enumerate(TASK_GROUPS):
        room = rooms[room_index]
        creator = teachers[room_index % len(teachers)]
        for task_index, (title, skills, difficulty) in enumerate(task_group):
            starts_at = now - timedelta(days=1)
            due_at = now + timedelta(days=8 + room_index * 3 + task_index)
            task = _get_or_create(
                db, Task, {"room_id": room.id, "title": title}, {
                    "creator_id": creator.id,
                    "description": f"Demo assignment for {room.topic}. Focus skills: {skills}.",
                    "instructions": (
                        f"Complete the activity, document your approach, and reflect on your use of {skills}."
                    ),
                    "difficulty": difficulty,
                    "status": TaskStatus.PUBLISHED,
                    "starts_at": starts_at,
                    "due_at": due_at,
                    "max_score": 100,
                    "allow_resubmission": True,
                    "max_attempts": 3,
                }, counts, "tasks", update_existing=True,
            )
            tasks.append(task)

    for index, student in enumerate(students):
        task = tasks[index % len(tasks)]
        existing_submission = db.scalar(select(Submission).where(
            Submission.task_id == task.id,
            Submission.user_id == student.id,
            Submission.attempt_number == 1,
        ))
        if existing_submission is None:
            db.add(Submission(
                task_id=task.id,
                user_id=student.id,
                content="Demo submission: documented the approach, initial findings, and next validation steps.",
                attempt_number=1,
                status=SubmissionStatus.SUBMITTED,
                submitted_at=now,
            ))
            counts["submissions"] += 1

    for index, (title, kind, organization, location, required_skills) in enumerate(OPPORTUNITIES):
        owner = (
            accounts[UserRole.TEACHER][index % len(teachers)]
            if kind == OpportunityType.RESEARCH
            else accounts[UserRole.ALUMNI][index % len(accounts[UserRole.ALUMNI])]
        )
        description = (
            "DEMO DATA ONLY — this is not a verified real-world opening and no real application is accepted. "
            f"Sample role for workflow testing. Eligibility: current students with relevant coursework or projects. "
            f"Required skills: {', '.join(required_skills)}. "
            "Application information: use this listing only to test in-platform discovery; there is no external application link. "
            "Reviewers would assess a short portfolio summary and a brief explanation of interest."
        )
        _get_or_create(
            db, Opportunity, {"owner_id": owner.id, "title": f"[DEMO] {title} {index + 1:02d}"}, {
                "description": description,
                "opportunity_type": kind,
                "organization": organization,
                "location": location,
                "application_url": None,
                "deadline": now + timedelta(days=30 + index),
                "status": OpportunityStatus.PUBLISHED,
            }, counts, "opportunities", update_existing=True,
        )

    for title, description, url, difficulty, skill_names in RESOURCES:
        resource = _get_or_create(
            db, Resource, {"url": url}, {
                "title": title,
                "description": description,
                "difficulty": difficulty,
            }, counts, "learning_resources",
        )
        for skill_name in skill_names:
            skill = skill_map[skill_name]
            association = db.scalar(select(resource_skills.c.resource_id).where(
                resource_skills.c.resource_id == resource.id,
                resource_skills.c.skill_id == skill.id,
            ))
            if association is None:
                db.execute(insert(resource_skills).values(
                    resource_id=resource.id,
                    skill_id=skill.id,
                ))
                counts["resource_skills"] += 1

    for index, (slug, title, status_value, mode_value, skills) in enumerate(HACKATHONS):
        status = HackathonStatus(status_value)
        mode = HackathonParticipationMode(mode_value)
        if status == HackathonStatus.COMPLETED:
            registration_start = now - timedelta(days=55)
            registration_end = now - timedelta(days=34)
            start_at = now - timedelta(days=32)
            end_at = now - timedelta(days=30)
        else:
            registration_start = now - timedelta(days=2)
            registration_end = now + timedelta(days=12 + index)
            start_at = now + timedelta(days=20 + index * 3)
            end_at = start_at + timedelta(days=2)
        hackathon = _get_or_create(
            db, Hackathon, {"slug": slug}, {
                "organizer_id": teachers[index % len(teachers)].id,
                "title": title,
                "description": (
                    "DEMO EVENT for platform testing. Participants should form a team, choose a scoped problem, "
                    f"and present a short prototype. Suggested skills: {', '.join(skills)}. "
                    "Eligibility: current T2S students; no external registration is required."
                ),
                "status": status,
                "visibility": HackathonVisibility.PUBLIC,
                "participation_mode": mode,
                "start_at": start_at,
                "end_at": end_at,
                "registration_start_at": registration_start,
                "registration_end_at": registration_end,
                "participant_limit": 100,
                "team_size_min": 2,
                "team_size_max": 4,
                "published_at": now,
                "closed_at": end_at if status == HackathonStatus.COMPLETED else None,
                "completed_at": end_at if status == HackathonStatus.COMPLETED else None,
            }, counts, "hackathons", update_existing=True,
        )
        if db.get(HackathonEligibleRole, (hackathon.id, UserRole.STUDENT)) is None:
            db.add(HackathonEligibleRole(hackathon_id=hackathon.id, role=UserRole.STUDENT))
            counts["hackathon_eligible_roles"] += 1

    for index, student in enumerate(students):
        notification_title = f"[DEMO] New learning activity for {STUDENTS[index]['interests'][0]}"
        if db.scalar(select(Notification.id).where(
            Notification.recipient_id == student.id,
            Notification.title == notification_title,
        )) is None:
            db.add(Notification(
                recipient_id=student.id,
                actor_id=teachers[index % len(teachers)].id,
                notification_type=NotificationType.STUDENT_REMINDER,
                title=notification_title,
                body="DEMO notification for testing the in-app inbox; no real-world action is required.",
            ))
            counts["notifications"] += 1

        reminder_title = f"[DEMO] Review {ROOMS[index % len(ROOMS)][2]} learning plan"
        reminder = db.scalar(select(StudentReminder).where(
            StudentReminder.user_id == student.id,
            StudentReminder.title == reminder_title,
        ))
        remind_at = now + timedelta(days=2 + index)
        if reminder is None:
            db.add(StudentReminder(
                user_id=student.id,
                task_id=tasks[index % len(tasks)].id,
                title=reminder_title,
                remind_at=remind_at,
                timezone="UTC",
                status="PENDING",
            ))
            counts["student_reminders"] += 1
        else:
            reminder.task_id = tasks[index % len(tasks)].id
            reminder.remind_at = remind_at
            reminder.timezone = "UTC"
            reminder.status = "PENDING"
            reminder.delivered_at = None

    guidance_records = (
        (
            CareerGuidanceTopic.CAREER_ADVICE,
            "Turning coursework into career evidence",
            "DEMO GUIDANCE — describe the problem, your contribution, the tools you used, and what you learned. "
            "Use only examples that reflect your own work.",
        ),
        (
            CareerGuidanceTopic.INTERVIEW_PREPARATION,
            "Practice structured interview stories",
            "DEMO GUIDANCE — prepare concise situation, action, and result examples. "
            "Do not claim outcomes or experience that you cannot support.",
        ),
        (
            CareerGuidanceTopic.CV_GUIDANCE,
            "Make a student CV easy to scan",
            "DEMO GUIDANCE — prioritize relevant coursework and projects, quantify only verifiable outcomes, "
            "and tailor the document to each role.",
        ),
        (
            CareerGuidanceTopic.PORTFOLIO_GUIDANCE,
            "Write useful project portfolio notes",
            "DEMO GUIDANCE — include a clear project goal, your role, decisions, limitations, and links only "
            "to work you are comfortable sharing.",
        ),
    )
    for index, (topic, title, content) in enumerate(guidance_records):
        owner = accounts[UserRole.ALUMNI][index % len(accounts[UserRole.ALUMNI])]
        _get_or_create(
            db,
            CareerGuidance,
            {"alumni_id": owner.id, "title": f"[DEMO] {title}"},
            {
                "content": content,
                "topic": topic,
                "status": CareerGuidanceStatus.PUBLISHED,
                "published_at": now,
            },
            counts,
            "career_guidance",
        )

    for index in range(10):
        student = students[index]
        mentor = accounts[UserRole.ALUMNI][index % len(accounts[UserRole.ALUMNI])]
        status_value = MentorshipStatus.PENDING if index < 5 else MentorshipStatus.ACCEPTED
        _get_or_create(
            db,
            MentorshipRequest,
            {
                "student_id": student.id,
                "alumni_id": mentor.id,
                "message": f"[DEMO] Mentorship request from {student.full_name}",
            },
            {
                "response": None if status_value == MentorshipStatus.PENDING else
                "DEMO response — this is sample status data.",
                "status": status_value,
                "responded_at": None if status_value == MentorshipStatus.PENDING else now,
            },
            counts,
            "mentorship_requests",
        )

    return counts


def seed_demo_data(settings: Settings | None = None) -> dict[str, int]:
    settings = settings or Settings()
    if settings.app_env.lower() != "development":
        raise RuntimeError("Demo data may only be seeded when APP_ENV=development.")
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL must point to a local SQLite database.")
    database_url = settings.database_url.get_secret_value()
    if not database_url.startswith("sqlite:"):
        raise RuntimeError("Demo data seeding requires a SQLite database.")

    backend_root = Path(__file__).resolve().parents[2]
    alembic_config = Config(str(backend_root / "alembic.ini"))
    alembic_config.set_main_option("script_location", str(backend_root / "alembic"))
    engine = create_db_engine(settings)
    try:
        with engine.connect() as connection:
            alembic_config.attributes["connection"] = connection
            command.upgrade(alembic_config, "head")
        with Session(engine) as db, db.begin():
            counts = _seed(db, datetime.now(UTC))
        return dict(counts)
    finally:
        engine.dispose()


def main() -> int:
    inserted = seed_demo_data()
    total = sum(inserted.values())
    print(f"Demo seed complete: {total} records inserted.")
    for category, count in sorted(inserted.items()):
        print(f"  {category}: {count}")
    for role, password in PASSWORDS.items():
        emails = ", ".join(_email(role, i) for i in range(
            len(STUDENTS) if role == UserRole.STUDENT
            else len(TEACHERS) if role == UserRole.TEACHER
            else len(ALUMNI)
        ))
        print(f"{role.value} credentials: {emails} / {password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
