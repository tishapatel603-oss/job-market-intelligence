import re

import streamlit as st
import pandas as pd

from utils.helpers import (
    get_skill_list,
    normalize_market_skill,
    is_actionable_skill,
)


# ============================================================
# UI STYLE
# ============================================================

def apply_role_explorer_style():
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        div[data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.08);
            padding: 1rem;
            border-radius: 12px;
            border: 1px solid rgba(128, 128, 128, 0.15);
        }

        div[data-testid="stMetricLabel"] {
            font-size: 0.85rem;
        }

        div[data-testid="stMetricValue"] {
            font-weight: 700;
        }

        div[data-testid="stAlert"] {
            border-radius: 10px;
        }

        div.stButton > button {
            border-radius: 10px;
            font-weight: 600;
        }

        div[data-testid="stDataFrame"] {
            border-radius: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# ROLE SEARCH DATA
# ============================================================

@st.cache_data
def prepare_role_search_data(data):
    """
    Prepare role names and posting counts for fast searching.
    """

    role_series = (
        data["normalized_job_title"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    valid_mask = (
        (role_series != "")
        & (role_series.str.lower() != "nan")
        & (
            ~role_series.str.lower().isin(
                {
                    "other",
                    "other data & ai",
                    "other data and ai",
                }
            )
        )
    )

    role_series = role_series[valid_mask]

    role_counts = role_series.value_counts()

    return [
        (
            role,
            role.lower(),
            int(count),
        )
        for role, count in role_counts.items()
    ]


# ============================================================
# ROLE SEARCH CLEANING
# ============================================================

def clean_role_search_input(search_text):
    """
    Allows natural-language searches such as:

    Data Scientist
    I want to become a Data Scientist
    I want to be a Data Scientist
    I want to work as a Data Scientist
    Career as Data Scientist
    Become a Data Scientist
    """

    if not search_text:
        return ""

    text = str(search_text).strip()

    if not text:
        return ""

    text = re.sub(r"\s+", " ", text)

    patterns = [
        r"^i\s+want\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+want\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+want\s+to\s+work\s+as\s+(?:a|an)?\s*",
        r"^i\s+want\s+to\s+work\s+in\s*",
        r"^i\s+would\s+like\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+would\s+like\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+would\s+like\s+to\s+work\s+as\s+(?:a|an)?\s*",
        r"^my\s+goal\s+is\s+to\s+become\s+(?:a|an)?\s*",
        r"^my\s+goal\s+is\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+am\s+looking\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+am\s+looking\s+for\s+(?:a|an)?\s*",
        r"^career\s+as\s+(?:a|an)?\s*",
        r"^career\s+in\s*",
        r"^become\s+(?:a|an)?\s*",
    ]

    for pattern in patterns:
        text = re.sub(
            pattern,
            "",
            text,
            flags=re.IGNORECASE,
        )

    return text.strip()


# ============================================================
# SEARCH ROLES
# ============================================================

def search_roles(role_search_data, search_text, max_results=100):
    """
    Search roles using:

    1. Exact match
    2. Starts-with match
    3. Contains match

    Frequency is used as a secondary ranking signal.
    """

    if not search_text:
        return []

    query = search_text.strip().lower()

    if not query:
        return []

    exact_matches = []
    starts_with_matches = []
    contains_matches = []

    for role, role_lower, count in role_search_data:

        if role_lower == query:

            exact_matches.append(
                (role, count)
            )

        elif role_lower.startswith(query):

            starts_with_matches.append(
                (role, count)
            )

        elif query in role_lower:

            contains_matches.append(
                (role, count)
            )

    exact_matches.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    starts_with_matches.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    contains_matches.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    combined = (
        exact_matches
        + starts_with_matches
        + contains_matches
    )

    return [
        role
        for role, count in combined[:max_results]
    ]


# ============================================================
# ROLE ANALYSIS HELPERS
# ============================================================

def get_clean_series(series):
    """
    Return a cleaned string series.
    """

    cleaned = (
        series
        .dropna()
        .astype(str)
        .str.strip()
    )

    return cleaned[
        (cleaned != "")
        & (cleaned.str.lower() != "nan")
    ]


def calculate_skill_demand(selected_jobs):
    """
    Calculate how frequently each skill appears
    across job postings for the selected role.
    """

    skill_counts = {}

    for value in selected_jobs["skills_parsed"]:

        skills = get_skill_list(value)

        unique_skills = set()

        for skill in skills:

            normalized = normalize_market_skill(skill)

            if not normalized:
                continue

            if not is_actionable_skill(normalized):
                continue

            unique_skills.add(normalized)

        for skill in unique_skills:

            skill_counts[skill] = (
                skill_counts.get(skill, 0) + 1
            )

    if not skill_counts:

        return pd.DataFrame(
            columns=[
                "Skill",
                "Job Postings",
                "Demand %",
            ]
        )

    job_count = len(selected_jobs)

    skills_df = pd.DataFrame(
        list(skill_counts.items()),
        columns=[
            "Skill",
            "Job Postings",
        ],
    )

    skills_df["Demand %"] = (
        skills_df["Job Postings"]
        / job_count
        * 100
    ).round(1)

    return (
        skills_df
        .sort_values(
            "Job Postings",
            ascending=False,
        )
        .reset_index(drop=True)
    )


# ============================================================
# MAIN PAGE
# ============================================================

def show_page(df):

    apply_role_explorer_style()

    # ========================================================
    # PAGE HEADER
    # ========================================================

    st.title("🧭 Job Role Explorer")

    st.markdown(
        """
        Explore real job roles in the Indian job market and
        understand the **demand, salary, skills, locations,
        companies, work modes, and experience requirements**
        associated with each role.
        """
    )

    st.caption(
        "Explore role-specific market intelligence from "
        "the available job postings."
    )

    # ========================================================
    # REQUIRED COLUMN CHECK
    # ========================================================

    required_columns = [
        "normalized_job_title",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        st.error(
            "❌ Required columns are missing from the dataset."
        )

        st.write(
            "Missing columns:",
            missing_columns,
        )

        return

    # ========================================================
    # PREPARE ROLES
    # ========================================================

    role_search_data = prepare_role_search_data(df)

    if not role_search_data:

        st.warning(
            "No searchable job roles were found."
        )

        return

    total_roles = len(role_search_data)

    # ========================================================
    # ROLE SEARCH
    # ========================================================

    st.header("🎯 Find a Job Role")

    st.markdown(
        "Search for a specific role to explore its "
        "job-market profile."
    )

    st.caption(
        f"{total_roles:,} specific job roles available."
    )

    search_term = st.text_input(
        "What role are you interested in?",
        placeholder=(
            "Try: Data Scientist or "
            "I want to become a Data Scientist"
        ),
        help=(
            "Enter a job role or describe the career "
            "you want to explore."
        ),
        key="role_search",
    )

    cleaned_search = clean_role_search_input(
        search_term
    )

    # ========================================================
    # SEARCH RESULTS
    # ========================================================

    if cleaned_search:

        matching_roles = search_roles(
            role_search_data,
            cleaned_search,
            max_results=100,
        )

        if not matching_roles:

            st.warning(
                "No matching job roles were found."
            )

            st.info(
                "Try a broader search such as "
                "'data', 'developer', 'engineer', "
                "or 'analyst'."
            )

            return

        st.caption(
            f"Showing {len(matching_roles):,} matching roles."
        )

    else:

        matching_roles = [
            role
            for role, role_lower, count
            in role_search_data[:100]
        ]

        st.info(
            "👆 Search for a role to explore its job market."
        )

    # ========================================================
    # ROLE SELECTOR
    # ========================================================

    selected_role = st.selectbox(
        "Select a job role",
        matching_roles,
        key="explorer_selected_role",
    )

    if not selected_role:

        return

    # ========================================================
    # GET SELECTED JOBS
    # ========================================================

    role_mask = (
        df["normalized_job_title"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
        == selected_role.strip().lower()
    )

    selected_jobs = df.loc[role_mask]

    if selected_jobs.empty:

        st.warning(
            "No job postings were found for this role."
        )

        return

    # ========================================================
    # ROLE HEADER
    # ========================================================

    st.divider()

    st.header(
        f"📌 {selected_role}"
    )

    st.caption(
        "Market intelligence based on job postings "
        "available in the dataset."
    )

    job_count = len(selected_jobs)

    # ========================================================
    # BASIC METRICS
    # ========================================================

    # Companies
    company_count = 0

    if "companyName" in selected_jobs.columns:

        company_series = get_clean_series(
            selected_jobs["companyName"]
        )

        company_count = company_series.nunique()

    # Locations
    location_count = 0

    location_column = None

    if "city" in selected_jobs.columns:

        location_column = "city"

    elif "location_clean" in selected_jobs.columns:

        location_column = "location_clean"

    elif "location" in selected_jobs.columns:

        location_column = "location"

    if location_column:

        location_series = get_clean_series(
            selected_jobs[location_column]
        )

        location_count = location_series.nunique()

    # Salary records
    salary_count = 0

    if "averageSalary" in selected_jobs.columns:

        salary_series = pd.to_numeric(
            selected_jobs["averageSalary"],
            errors="coerce",
        )

        salary_count = int(
            salary_series
            .dropna()
            .gt(0)
            .sum()
        )

    # ========================================================
    # METRIC CARDS
    # ========================================================

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "💼 Job Postings",
            f"{job_count:,}",
        )

    with col2:

        st.metric(
            "🏢 Companies",
            f"{company_count:,}",
        )

    with col3:

        st.metric(
            "📍 Locations",
            f"{location_count:,}",
        )

    with col4:

        st.metric(
            "💰 Salary Records",
            f"{salary_count:,}",
        )

    # ========================================================
    # SALARY ANALYSIS
    # ========================================================

    st.divider()

    st.header("💰 Salary Intelligence")

    st.markdown(
        "Explore the disclosed salary range for this role."
    )

    if "averageSalary" in selected_jobs.columns:

        salaries = pd.to_numeric(
            selected_jobs["averageSalary"],
            errors="coerce",
        ).dropna()

        # Same sensible lower bound used elsewhere
        salaries = salaries[
            salaries >= 50000
        ]

        if not salaries.empty:

            salary_col1, salary_col2, salary_col3, salary_col4 = (
                st.columns(4)
            )

            with salary_col1:

                st.metric(
                    "Average Salary",
                    f"₹{salaries.mean():,.0f}",
                )

            with salary_col2:

                st.metric(
                    "Median Salary",
                    f"₹{salaries.median():,.0f}",
                )

            with salary_col3:

                st.metric(
                    "Lowest Salary",
                    f"₹{salaries.min():,.0f}",
                )

            with salary_col4:

                st.metric(
                    "Highest Salary",
                    f"₹{salaries.max():,.0f}",
                )

            st.caption(
                "Salary statistics use disclosed salary records "
                "of ₹50,000 or more."
            )

        else:

            st.info(
                "There is not enough salary data "
                "for this role."
            )

    else:

        st.info(
            "Salary information is not available."
        )

    # ========================================================
    # LOCATIONS + WORK MODE
    # ========================================================

    st.divider()

    location_col, work_mode_col = st.columns(2)

    # --------------------------------------------------------
    # LOCATIONS
    # --------------------------------------------------------

    with location_col:

        st.subheader("📍 Top Hiring Locations")

        st.caption(
            "Locations with the highest number of postings "
            "for this role."
        )

        if location_column:

            location_counts = (
                get_clean_series(
                    selected_jobs[location_column]
                )
                .value_counts()
                .head(10)
            )

            if not location_counts.empty:

                location_display = (
                    location_counts
                    .rename("Job Postings")
                    .to_frame()
                )

                st.dataframe(
                    location_display,
                    use_container_width=True,
                    hide_index=False,
                )

            else:

                st.info(
                    "Location information is not available."
                )

        else:

            st.info(
                "Location information is not available."
            )

    # --------------------------------------------------------
    # WORK MODE
    # --------------------------------------------------------

    with work_mode_col:

        st.subheader("🏠 Work Mode")

        st.caption(
            "Distribution of work arrangements found "
            "in the role's postings."
        )

        if "work_mode" in selected_jobs.columns:

            work_modes = get_clean_series(
                selected_jobs["work_mode"]
            )

            work_mode_counts = (
                work_modes
                .value_counts()
            )

            if not work_mode_counts.empty:

                work_mode_display = (
                    work_mode_counts
                    .rename("Job Postings")
                    .to_frame()
                )

                st.dataframe(
                    work_mode_display,
                    use_container_width=True,
                    hide_index=False,
                )

            else:

                st.info(
                    "Work-mode information is not available."
                )

        else:

            st.info(
                "Work-mode information is not available."
            )

    # ========================================================
    # COMPANIES
    # ========================================================

    st.divider()

    st.header("🏢 Companies Hiring")

    st.caption(
        "Companies with the highest number of postings "
        "for this role."
    )

    if "companyName" in selected_jobs.columns:

        company_counts = (
            get_clean_series(
                selected_jobs["companyName"]
            )
            .value_counts()
            .head(15)
        )

        if not company_counts.empty:

            company_display = (
                company_counts
                .rename("Job Postings")
                .to_frame()
            )

            st.dataframe(
                company_display,
                use_container_width=True,
                hide_index=False,
            )

        else:

            st.info(
                "Company information is not available."
            )

    else:

        st.info(
            "Company information is not available."
        )

    # ========================================================
    # EXPERIENCE
    # ========================================================

    st.divider()

    st.header("🧑‍💼 Experience Requirements")

    st.caption(
        "Experience ranges requested across job postings "
        "for this role."
    )

    if "experience" in selected_jobs.columns:

        experience_counts = (
            get_clean_series(
                selected_jobs["experience"]
            )
            .value_counts()
            .head(15)
        )

        if not experience_counts.empty:

            experience_display = (
                experience_counts
                .rename("Job Postings")
                .to_frame()
            )

            st.dataframe(
                experience_display,
                use_container_width=True,
                hide_index=False,
            )

        else:

            st.info(
                "Experience information is not available."
            )

    else:

        st.info(
            "Experience information is not available."
        )

    # ========================================================
    # TOP SKILLS
    # ========================================================

    st.divider()

    st.header("🧠 Most Demanded Skills")

    st.caption(
        "Skills ranked by how frequently they appear "
        "across postings for this role."
    )

    if "skills_parsed" in selected_jobs.columns:

        skills_df = calculate_skill_demand(
            selected_jobs
        )

        if not skills_df.empty:

            display_skills = skills_df.head(15).copy()

            st.dataframe(
                display_skills,
                use_container_width=True,
                hide_index=True,
            )

        else:

            st.info(
                "Skill information is not available "
                "for this role."
            )

    else:

        st.info(
            "Skill information is not available."
        )

    # ========================================================
    # ROLE INSIGHTS
    # ========================================================

    st.divider()

    st.header("💡 Role Insights")

    st.caption(
        "A quick summary of the strongest market signals "
        "for this role."
    )

    insight_col1, insight_col2 = st.columns(2)

    # --------------------------------------------------------
    # TOP LOCATION INSIGHT
    # --------------------------------------------------------

    with insight_col1:

        if location_column:

            location_counts = (
                get_clean_series(
                    selected_jobs[location_column]
                )
                .value_counts()
            )

            if not location_counts.empty:

                top_location = location_counts.index[0]
                top_location_count = location_counts.iloc[0]

                st.info(
                    f"📍 **{top_location}** has the highest "
                    f"number of postings for this role "
                    f"({top_location_count:,})."
                )

    # --------------------------------------------------------
    # TOP SKILL INSIGHT
    # --------------------------------------------------------

    with insight_col2:

        if "skills_parsed" in selected_jobs.columns:

            skills_df = calculate_skill_demand(
                selected_jobs
            )

            if not skills_df.empty:

                top_skill = skills_df.iloc[0]["Skill"]
                top_skill_demand = skills_df.iloc[0]["Demand %"]

                st.info(
                    f"🧠 **{top_skill}** is the most demanded "
                    f"skill, appearing in approximately "
                    f"**{top_skill_demand:.1f}%** of postings."
                )

    # ========================================================
    # PREPARE FOR THIS ROLE
    # ========================================================

    st.divider()

    st.header("🎯 Prepare for This Role")

    st.markdown(
        "Want to know which skills you should learn for "
        "this role? Use the **Skill Gap Analyzer** to "
        "compare your current skills with actual market demand."
    )

    st.success(
        f"Selected role: **{selected_role}**"
    )

    # ========================================================
    # FOOTER NOTE
    # ========================================================

    st.divider()

    st.caption(
        "💡 **How to use this analysis:** "
        "These insights summarize patterns found in the "
        "available job postings. Salary, skill, location, "
        "and experience information may vary across employers."
    )