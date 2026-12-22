import sys
from pathlib import Path


# ============================================================
# IMPORT RECOMMENDATION ENGINE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENGINE_PATH = BASE_DIR / "notebooks"

if str(ENGINE_PATH) not in sys.path:
    sys.path.append(str(ENGINE_PATH))

try:
    from recommendation_engine import normalize_skill

    ENGINE_AVAILABLE = True

except Exception as e:

    ENGINE_AVAILABLE = False
    ENGINE_ERROR = str(e)

    def normalize_skill(skill):
        """
        Fallback skill normalization if the recommendation
        engine cannot be imported.
        """

        return str(skill).strip().lower()


# ============================================================
# SKILL HELPERS
# ============================================================

def get_skill_list(value):
    """
    Convert skills_parsed values into a clean list.

    Handles lists, tuples, sets and strings.
    """

    if isinstance(value, (list, tuple, set)):

        return [
            str(skill).strip()
            for skill in value
            if str(skill).strip()
        ]

    if isinstance(value, str):

        return [
            skill.strip()
            for skill in value.split(",")
            if skill.strip()
        ]

    return []


def clean_user_skills(skills_input):
    """
    Normalize skills entered by the user.
    """

    skills = [
        skill.strip()
        for skill in skills_input.split(",")
        if skill.strip()
    ]

    cleaned = []

    for skill in skills:

        try:
            normalized = normalize_skill(skill)

        except Exception:

            normalized = skill.lower().strip()

        if normalized:

            cleaned.append(normalized)

    return list(dict.fromkeys(cleaned))


def normalize_market_skill(skill):
    """
    Normalize a market skill using the recommendation
    engine's normalization logic.
    """

    skill = str(skill).strip()

    if not skill:
        return None

    try:

        return normalize_skill(skill)

    except Exception:

        return skill.lower().strip()


# ============================================================
# ROLE HELPERS
# ============================================================

def get_role_column(data):
    """
    Select the best available job-role column.

    Priority:
    1. normalized_job_title
    2. target_role
    3. title

    normalized_job_title is now the primary role field
    used by the Job Market Intelligence application.
    """

    if "normalized_job_title" in data.columns:

        return "normalized_job_title"

    elif "target_role" in data.columns:

        return "target_role"

    elif "title" in data.columns:

        return "title"

    return None


def get_clean_role_counts(data, role_column):
    """
    Return clean role frequencies.
    """

    role_counts = (
        data[role_column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    role_counts = role_counts[
        (role_counts != "")
        &
        (role_counts.str.lower() != "nan")
    ]

    return role_counts.value_counts()


# ============================================================
# GENERIC / NON-ACTIONABLE SKILLS
# ============================================================

GENERIC_SKILLS = {
    "data",
    "data science",
    "management",
    "business",
    "technology",
    "technical",
    "software",
    "computer",
    "engineering",
    "development",
    "analytics",
    "analysis",
    "information",
    "skills",
    "experience",
    "tools",
    "solutions",
    "services",
    "operations",
    "project",
    "projects",
    "communication",
    "leadership",
    "teamwork",
    "problem solving",
    "problem-solving"
}


def is_actionable_skill(skill):
    """
    Determine whether a skill is useful as a learning
    recommendation.

    Generic business/domain terms are excluded.
    """

    if not skill:

        return False

    normalized = str(skill).strip().lower()

    if normalized in GENERIC_SKILLS:

        return False

    return True