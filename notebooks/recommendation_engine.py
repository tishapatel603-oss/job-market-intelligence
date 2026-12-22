"""
recommendation_engine.py

Job recommendation and matching engine
for the Job Market Intelligence application.
"""

import re
import pandas as pd


# ============================================================
# SKILL NORMALIZATION
# ============================================================

def normalize_skill(skill):
    """Normalize a skill for comparison."""

    skill = str(skill).lower().strip()

    skill = re.sub(
        r"^[^a-z0-9+#.]+|[^a-z0-9+#.]+$",
        "",
        skill
    )

    skill = skill.replace("&", " and ")
    skill = re.sub(r"[-_/]+", " ", skill)
    skill = re.sub(r"\s+", " ", skill)

    return skill.strip(" .,;:")


def skill_matches(candidate_skill, job_skill):
    """Check whether a candidate skill matches a job skill."""

    candidate = normalize_skill(candidate_skill)
    job = normalize_skill(job_skill)

    if not candidate or not job:
        return False

    if candidate == job:
        return True

    pattern = r"\b" + re.escape(candidate) + r"\b"

    return bool(re.search(pattern, job))


def get_matched_skills(job_skills, candidate_skills):
    """Return candidate skills that match the job skills."""

    matched = []

    if not isinstance(job_skills, (list, tuple, set)):
        return matched

    for candidate_skill in candidate_skills:
        for job_skill in job_skills:

            if skill_matches(candidate_skill, job_skill):
                matched.append(candidate_skill)
                break

    return matched


def calculate_skill_score(job_skills, candidate_skills):
    """
    Calculate skill compatibility from 0 to 100.

    70% candidate skill match.
    30% job skill coverage.
    """

    matched_skills = get_matched_skills(
        job_skills,
        candidate_skills
    )

    matched_count = len(matched_skills)

    candidate_skill_match = (
        matched_count / len(candidate_skills) * 100
        if candidate_skills
        else 0
    )

    unique_job_skills = {
        normalize_skill(skill)
        for skill in job_skills
        if normalize_skill(skill)
    }

    job_skill_coverage = (
        matched_count / len(unique_job_skills) * 100
        if unique_job_skills
        else 0
    )

    score = (
        candidate_skill_match * 0.70
        + job_skill_coverage * 0.30
    )

    return score, matched_skills


# ============================================================
# ROLE RELEVANCE
# ============================================================

DATA_ROLE_KEYWORDS = {
    "data scientist": [
        "data scientist",
        "data science",
        "machine learning",
        "ml engineer",
        "ai engineer",
        "artificial intelligence",
        "nlp engineer",
        "deep learning",
        "research scientist",
    ],

    "data analyst": [
        "data analyst",
        "business analyst",
        "business intelligence",
        "bi analyst",
        "reporting analyst",
        "analytics analyst",
        "data analytics",
    ],

    "data engineer": [
        "data engineer",
        "big data engineer",
        "etl developer",
        "etl engineer",
        "data platform",
        "data warehouse",
        "data pipeline",
    ],

    "software developer": [
        "software engineer",
        "software developer",
        "python developer",
        "backend developer",
        "backend engineer",
        "full stack developer",
        "full stack engineer",
        "application developer",
        "web developer",
    ],

    "devops": [
        "devops",
        "site reliability",
        "sre engineer",
        "cloud engineer",
        "platform engineer",
        "infrastructure engineer",
    ],

    "frontend": [
        "frontend developer",
        "front end developer",
        "frontend engineer",
        "front end engineer",
        "ui developer",
        "web designer",
    ],
}


def get_role_text(row):
    """Return the most useful job-role text."""

    role_values = []

    for column in [
        "normalized_job_title",
        "title",
        "target_role",
        "job_field",
    ]:

        value = row.get(column)

        if value is not None:

            try:
                if pd.isna(value):
                    continue
            except Exception:
                pass

            text = str(value).strip().lower()

            if text:
                role_values.append(text)

    return " ".join(role_values)


def get_candidate_role_profile(candidate_skills):
    """
    Infer likely career families from candidate skills.
    """

    normalized_skills = {
        normalize_skill(skill)
        for skill in candidate_skills
        if normalize_skill(skill)
    }

    profiles = {}

    data_science_skills = {
        "python",
        "machine learning",
        "deep learning",
        "tensorflow",
        "pytorch",
        "scikit learn",
        "sklearn",
        "natural language processing",
        "nlp",
        "artificial intelligence",
        "statistics",
        "data science",
    }

    data_analytics_skills = {
        "sql",
        "excel",
        "power bi",
        "tableau",
        "data analysis",
        "data analytics",
        "business intelligence",
        "statistics",
    }

    data_engineering_skills = {
        "python",
        "sql",
        "spark",
        "apache spark",
        "hadoop",
        "etl",
        "data engineering",
        "airflow",
        "kafka",
        "databricks",
    }

    software_skills = {
        "python",
        "java",
        "javascript",
        "c++",
        "c",
        "react",
        "node js",
        "node",
        "html",
        "css",
        "django",
        "flask",
        "fastapi",
    }

    devops_skills = {
        "docker",
        "kubernetes",
        "aws",
        "azure",
        "gcp",
        "devops",
        "jenkins",
        "terraform",
        "linux",
    }

    profiles["data scientist"] = len(
        normalized_skills & data_science_skills
    )

    profiles["data analyst"] = len(
        normalized_skills & data_analytics_skills
    )

    profiles["data engineer"] = len(
        normalized_skills & data_engineering_skills
    )

    profiles["software developer"] = len(
        normalized_skills & software_skills
    )

    profiles["devops"] = len(
        normalized_skills & devops_skills
    )

    return profiles


def role_relevance_score(
    row,
    candidate_skills,
    job_field=None
):
    """
    Calculate job-role relevance from 0 to 100.
    """

    role_text = get_role_text(row)

    if not role_text:
        return 50

    # --------------------------------------------------------
    # SPECIFIC JOB FIELD
    # --------------------------------------------------------

    if job_field and str(job_field).lower() not in {
        "any",
        "any field",
        "all",
        ""
    }:

        selected_field = normalize_skill(job_field)

        normalized_role = normalize_skill(
            row.get(
                "normalized_job_title",
                row.get("title", "")
            )
        )

        normalized_target = normalize_skill(
            row.get("target_role", "")
        )

        normalized_job_field = normalize_skill(
            row.get("job_field", "")
        )

        if (
            selected_field == normalized_job_field
            or selected_field == normalized_target
            or selected_field in normalized_role
            or normalized_role in selected_field
        ):
            return 100

        return 25

    # --------------------------------------------------------
    # ANY FIELD
    # --------------------------------------------------------

    profiles = get_candidate_role_profile(
        candidate_skills
    )

    strongest_profiles = sorted(
        profiles.items(),
        key=lambda item: item[1],
        reverse=True
    )

    strongest_profiles = [
        profile
        for profile, count in strongest_profiles
        if count > 0
    ]

    if not strongest_profiles:
        return 50

    matched_profiles = []

    for profile, keywords in DATA_ROLE_KEYWORDS.items():

        for keyword in keywords:

            if keyword in role_text:
                matched_profiles.append(profile)
                break

    if not matched_profiles:
        return 20

    strongest_profile = strongest_profiles[0]

    if strongest_profile in matched_profiles:
        return 100

    if any(
        profile in matched_profiles
        for profile in strongest_profiles[:3]
    ):
        return 80

    return 40


# ============================================================
# EXPERIENCE HELPERS
# ============================================================

def get_experience_range(row):
    """Get minimum and maximum required experience."""

    min_exp = row.get("minimumExperience")
    max_exp = row.get("maximumExperience")

    if pd.isna(min_exp):
        min_exp = row.get("experience_min")

    if pd.isna(max_exp):
        max_exp = row.get("experience_max")

    try:
        min_exp = float(min_exp)
        max_exp = float(max_exp)
    except (TypeError, ValueError):
        return None, None

    if pd.isna(min_exp) or pd.isna(max_exp):
        return None, None

    if max_exp < min_exp:
        min_exp, max_exp = max_exp, min_exp

    return min_exp, max_exp


# ============================================================
# EXPERIENCE COMPATIBILITY
# ============================================================

def experience_compatibility(row, candidate_experience):
    """Calculate experience compatibility from 0 to 100."""

    min_exp, max_exp = get_experience_range(row)

    if min_exp is None or max_exp is None:
        return 50

    try:
        candidate_experience = float(candidate_experience)
    except (TypeError, ValueError):
        return 50

    if min_exp <= candidate_experience <= max_exp:
        return 100

    if candidate_experience < min_exp:

        difference = min_exp - candidate_experience

        if difference < 1:
            return 85

        if difference < 2:
            return 70

        if difference < 3:
            return 50

        if difference < 5:
            return 30

        return 10

    difference = candidate_experience - max_exp

    if difference <= 1:
        return 90

    if difference <= 2:
        return 80

    if difference <= 4:
        return 65

    if difference <= 6:
        return 50

    return 35


def experience_gap_penalty(row, candidate_experience):
    """Calculate ranking penalty for experience mismatch."""

    min_exp, max_exp = get_experience_range(row)

    if min_exp is None or max_exp is None:
        return 0

    try:
        candidate_experience = float(candidate_experience)
    except (TypeError, ValueError):
        return 0

    if min_exp <= candidate_experience <= max_exp:
        return 0

    if candidate_experience < min_exp:

        difference = min_exp - candidate_experience

        if difference < 1:
            return 1

        if difference < 2:
            return 3

        if difference < 3:
            return 6

        if difference < 5:
            return 10

        return 15

    difference = candidate_experience - max_exp

    if difference <= 1:
        return 0

    if difference <= 2:
        return 1

    if difference <= 4:
        return 3

    if difference <= 6:
        return 5

    return 7


# ============================================================
# LOCATION HELPERS
# ============================================================

def normalize_location(value):
    """Normalize location text."""

    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass

    text = str(value).strip().lower()

    if not text:
        return ""

    text = text.replace("/", ",")
    text = text.replace("|", ",")
    text = re.sub(r"\s+", " ", text)

    return text


def get_job_locations(row):
    """Extract locations from available dataframe columns."""

    locations = []

    city_list = row.get("city_list")

    if isinstance(city_list, str):

        locations.extend(
            re.split(r"[,/|]+", city_list)
        )

    elif isinstance(city_list, (list, tuple, set)):

        locations.extend(city_list)

    location_clean = row.get("location_clean")

    if location_clean is not None:

        locations.extend(
            re.split(r"[,/|]+", str(location_clean))
        )

    location = row.get("location")

    if location is not None:

        locations.extend(
            re.split(r"[,/|]+", str(location))
        )

    cleaned = []

    for location_value in locations:

        normalized = normalize_location(
            location_value
        )

        if normalized:
            cleaned.append(normalized)

    return list(dict.fromkeys(cleaned))


def location_matches_preference(
    row,
    candidate_location
):
    """Return True if the job contains the preferred location."""

    preferred = normalize_location(
        candidate_location
    )

    if not preferred:
        return False

    preferred_parts = [
        part.strip()
        for part in re.split(
            r"[,/|]+",
            preferred
        )
        if part.strip()
    ]

    job_locations = get_job_locations(row)

    for preferred_part in preferred_parts:

        for job_location in job_locations:

            if preferred_part == job_location:
                return True

            if preferred_part in job_location:
                return True

            if job_location in preferred_part:
                return True

    return False


def location_compatibility(
    row,
    candidate_location
):
    """
    Location score.

    100 = preferred location
    75 = remote
    0 = different location
    """

    if not candidate_location:
        return 50

    if location_matches_preference(
        row,
        candidate_location
    ):
        return 100

    for location in get_job_locations(row):

        if "remote" in location:
            return 75

    return 0


# ============================================================
# WORK MODE
# ============================================================

def work_mode_compatibility(
    row,
    candidate_work_mode
):
    """Calculate work mode compatibility."""

    candidate = normalize_location(
        candidate_work_mode
    )

    job_mode = normalize_location(
        row.get("work_mode")
    )

    if job_mode == candidate:
        return 100

    if job_mode in {
        "",
        "not specified",
        "nan",
        "none"
    }:
        return 50

    return 0


# ============================================================
# SALARY
# ============================================================

def salary_compatibility(
    row,
    candidate_min_salary_lpa
):
    """Calculate salary compatibility."""

    candidate_salary = (
        candidate_min_salary_lpa * 100000
    )

    minimum = row.get("minimumSalary")
    maximum = row.get("maximumSalary")

    try:

        if pd.isna(minimum) or pd.isna(maximum):
            return 50

    except Exception:

        return 50

    if minimum >= candidate_salary:
        return 100

    if maximum < candidate_salary:
        return 0

    if minimum < candidate_salary <= maximum:
        return 75

    return 0


# ============================================================
# MATCH EXPLANATION
# ============================================================

def build_match_explanation(row):
    """Create a simple explanation for the recommendation."""

    parts = []

    if row["skill_score"] >= 60:

        parts.append(
            f"strong skill match "
            f"({row['matched_skill_count']} skills)"
        )

    elif row["skill_score"] > 0:

        parts.append(
            f"partial skill match "
            f"({row['matched_skill_count']} skills)"
        )

    if row["role_relevance_score"] >= 80:

        parts.append(
            "highly relevant career role"
        )

    elif row["role_relevance_score"] >= 50:

        parts.append(
            "relevant career direction"
        )

    if row["location_score"] == 100:

        parts.append(
            "in your target location"
        )

    elif row["location_score"] == 75:

        parts.append(
            "remote-friendly"
        )

    if row["salary_score"] >= 75:

        parts.append(
            "meets your salary expectations"
        )

    elif row["salary_score"] == 0:

        parts.append(
            "below your salary expectations"
        )

    if row["experience_score"] == 100:

        parts.append(
            "matches your experience level"
        )

    elif row["experience_score"] <= 30:

        parts.append(
            "has a significant experience gap"
        )

    elif row["experience_score"] <= 70:

        parts.append(
            "has an experience gap"
        )

    if row["work_mode_score"] == 100:

        parts.append(
            "matches your preferred work mode"
        )

    if not parts:
        return "Limited match on your criteria."

    return (
        "Good fit: "
        + ", ".join(parts)
        + "."
    )


# ============================================================
# MAIN RECOMMENDATION FUNCTION
# ============================================================

def recommend_jobs(
    data,
    candidate_skills,
    candidate_location=None,
    candidate_work_mode=None,
    candidate_min_salary_lpa=None,
    candidate_experience=None,
    job_field=None,
    min_matched_skills=1,
    n_jobs=20,
):
    """Recommend jobs based on candidate preferences."""

    if data is None or data.empty:
        return pd.DataFrame()

    if not candidate_skills:
        return pd.DataFrame()

    try:
        n_jobs = int(n_jobs)
    except (TypeError, ValueError):
        n_jobs = 20

    n_jobs = max(1, n_jobs)

    jobs = data.copy()

    # --------------------------------------------------------
    # JOB FIELD FILTER
    # --------------------------------------------------------

    if job_field:

        if str(job_field).lower() not in {
            "any",
            "any field",
            "all",
            ""
        }:

            if "job_field" not in jobs.columns:
                return pd.DataFrame()

            jobs = jobs[
                jobs["job_field"] == job_field
            ]

    # --------------------------------------------------------
    # SKILLS FILTER
    # --------------------------------------------------------

    if "skills_parsed" not in jobs.columns:
        return pd.DataFrame()

    jobs = jobs[
        jobs["skills_parsed"].apply(
            lambda skills: (
                isinstance(
                    skills,
                    (list, tuple, set)
                )
                and len(skills) > 0
            )
        )
    ]

    if jobs.empty:
        return pd.DataFrame()

    # --------------------------------------------------------
    # SCORE JOBS
    # --------------------------------------------------------

    results = []

    for _, job in jobs.iterrows():

        # ----------------------------------------------------
        # SKILLS
        # ----------------------------------------------------

        skill_score, matched_skills = (
            calculate_skill_score(
                job["skills_parsed"],
                candidate_skills
            )
        )

        if len(matched_skills) < min_matched_skills:
            continue

        # ----------------------------------------------------
        # ROLE RELEVANCE
        # ----------------------------------------------------

        role_score = role_relevance_score(
            job,
            candidate_skills,
            job_field
        )

        # ----------------------------------------------------
        # EXPERIENCE
        # ----------------------------------------------------

        if candidate_experience is not None:

            experience_score = (
                experience_compatibility(
                    job,
                    candidate_experience
                )
            )

            experience_penalty = (
                experience_gap_penalty(
                    job,
                    candidate_experience
                )
            )

        else:

            experience_score = 50
            experience_penalty = 0

        # ----------------------------------------------------
        # LOCATION
        # ----------------------------------------------------

        if candidate_location:

            location_score = (
                location_compatibility(
                    job,
                    candidate_location
                )
            )

        else:

            location_score = 50

        # ----------------------------------------------------
        # SALARY
        # ----------------------------------------------------

        if candidate_min_salary_lpa is not None:

            salary_score = (
                salary_compatibility(
                    job,
                    candidate_min_salary_lpa
                )
            )

        else:

            salary_score = 50

        # ----------------------------------------------------
        # WORK MODE
        # ----------------------------------------------------

        if candidate_work_mode:

            work_mode_score = (
                work_mode_compatibility(
                    job,
                    candidate_work_mode
                )
            )

        else:

            work_mode_score = 50

        # ----------------------------------------------------
        # MATCH SCORE
        #
        # Skills       = 40%
        # Experience   = 25%
        # Role         = 20%
        # Location     = 10%
        # Salary       = 5%
        # Work mode    = 0%
        # ----------------------------------------------------

        base_match_score = (
            skill_score * 0.40
            + experience_score * 0.25
            + role_score * 0.20
            + location_score * 0.10
            + salary_score * 0.05
        )

        # ----------------------------------------------------
        # EXPERIENCE PENALTY
        # ----------------------------------------------------

        match_score = (
            base_match_score
            - experience_penalty
        )

        match_score = max(
            0,
            min(
                100,
                match_score
            )
        )

        # ----------------------------------------------------
        # LOCATION PRIORITY
        # ----------------------------------------------------

        preferred_location = False

        if candidate_location:

            preferred_location = (
                location_matches_preference(
                    job,
                    candidate_location
                )
            )

        # ----------------------------------------------------
        # SAVE RESULT
        # ----------------------------------------------------

        results.append({

            "title": job.get("title"),

            "company": job.get(
                "company_clean",
                job.get("companyName")
            ),

            "location": job.get(
                "location_clean",
                job.get("location")
            ),

            "work_mode": job.get(
                "work_mode"
            ),

            "salary": job.get(
                "salary"
            ),

            "experience": job.get(
                "experience"
            ),

            "matched_skills": matched_skills,

            "matched_skill_count": len(
                matched_skills
            ),

            "skill_score": round(
                skill_score,
                1
            ),

            "role_relevance_score": round(
                role_score,
                1
            ),

            "experience_score": round(
                experience_score,
                1
            ),

            "experience_penalty": round(
                experience_penalty,
                1
            ),

            "location_score": round(
                location_score,
                1
            ),

            "salary_score": round(
                salary_score,
                1
            ),

            "work_mode_score": round(
                work_mode_score,
                1
            ),

            "match_score": round(
                match_score,
                1
            ),

            "_preferred_location": (
                preferred_location
            ),
        })

    # --------------------------------------------------------
    # CREATE DATAFRAME
    # --------------------------------------------------------

    recommendations = pd.DataFrame(
        results
    )

    if recommendations.empty:
        return recommendations

    # --------------------------------------------------------
    # EXPLANATIONS
    # --------------------------------------------------------

    recommendations[
        "match_explanation"
    ] = recommendations.apply(
        build_match_explanation,
        axis=1
    )

    # --------------------------------------------------------
    # LOCATION-AWARE RANKING
    # --------------------------------------------------------

    if candidate_location:

        preferred_jobs = (
            recommendations[
                recommendations[
                    "_preferred_location"
                ] == True
            ]
            .sort_values(
                by="match_score",
                ascending=False,
                kind="stable"
            )
        )

        other_jobs = (
            recommendations[
                recommendations[
                    "_preferred_location"
                ] == False
            ]
            .sort_values(
                by="match_score",
                ascending=False,
                kind="stable"
            )
        )

        preferred_jobs = preferred_jobs.head(
            n_jobs
        )

        remaining = (
            n_jobs
            - len(preferred_jobs)
        )

        if remaining > 0:

            other_jobs = other_jobs.head(
                remaining
            )

        else:

            other_jobs = other_jobs.head(0)

        recommendations = pd.concat(
            [
                preferred_jobs,
                other_jobs
            ],
            ignore_index=True
        )

    else:

        recommendations = (
            recommendations
            .sort_values(
                by="match_score",
                ascending=False,
                kind="stable"
            )
            .head(n_jobs)
            .reset_index(drop=True)
        )

    return recommendations.reset_index(
        drop=True
    )