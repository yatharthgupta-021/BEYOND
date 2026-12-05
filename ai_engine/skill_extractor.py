"""Skill extractor module using predefined keywords and regular expressions."""

import re

# Mapping of canonical skill names to their regex keyword/alias patterns.
# Order is preserved when returning matched skills.
SKILL_PATTERNS = {
    # Technical skills
    "Python": [r"python"],
    "Java": [r"java"],
    "C": [r"c"],
    "C++": [r"c\+\+", r"cpp", r"c\s+plus\s+plus"],
    "JavaScript": [r"javascript", r"js"],
    "HTML": [r"html", r"html5"],
    "CSS": [r"css", r"css3"],
    "React": [r"react", r"reactjs", r"react\.js"],
    "SQL": [r"sql"],
    "MySQL": [r"mysql"],
    "PostgreSQL": [r"postgresql", r"postgres"],
    "Machine Learning": [r"machine\s+learning", r"ml"],
    "Deep Learning": [r"deep\s+learning", r"dl"],
    "Artificial Intelligence": [r"artificial\s+intelligence", r"ai"],
    "Data Science": [r"data\s+science"],
    "Data Analysis": [r"data\s+analysis"],
    "Pandas": [r"pandas"],
    "NumPy": [r"numpy"],
    "Scikit-learn": [r"scikit[\s-]+learn", r"sklearn"],
    "TensorFlow": [r"tensorflow"],
    "PyTorch": [r"pytorch"],
    "FastAPI": [r"fastapi", r"fast\s+api"],
    "Flask": [r"flask"],
    "Git": [r"git"],
    "GitHub": [r"github"],
    "Microsoft Excel": [r"microsoft\s+excel", r"ms\s+excel", r"excel"],
    # Soft skills
    "Communication": [r"communication"],
    "Leadership": [r"leadership"],
    "Problem Solving": [r"problem[\s-]+solving"],
    "Teamwork": [r"teamwork", r"team\s+work"],
}

# Precompile patterns with custom token boundaries so symbols like C++ match
# cleanly and partial words (e.g., "Java" in "JavaScript", "Git" in "GitHub",
# "C" in "C++", "ML" in "HTML", or "AI" in "email") do not produce false matches.
_BOUNDARY_PREFIX = r"(?<![A-Za-z0-9_+#])"
_BOUNDARY_SUFFIX = r"(?![A-Za-z0-9_+#])"

COMPILED_SKILL_REGEXES = {
    skill_name: [
        re.compile(f"{_BOUNDARY_PREFIX}(?:{pattern}){_BOUNDARY_SUFFIX}", re.IGNORECASE)
        for pattern in patterns
    ]
    for skill_name, patterns in SKILL_PATTERNS.items()
}


def extract_skills(resume_text):
    """Extract unique canonical skills from resume text using keyword matching.

    Args:
        resume_text (str): Plain text extracted from a resume or profile.

    Returns:
        list[str]: Unique list of matched canonical skill names.
    """
    if not isinstance(resume_text, str) or not resume_text.strip():
        return []

    found_skills = []
    for skill_name, regex_list in COMPILED_SKILL_REGEXES.items():
        if any(regex.search(resume_text) for regex in regex_list):
            found_skills.append(skill_name)

    return found_skills
