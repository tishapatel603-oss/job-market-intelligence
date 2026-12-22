import re

import streamlit as st
import pandas as pd

from utils.helpers import (
    get_skill_list,
    clean_user_skills,
    normalize_market_skill,
    is_actionable_skill,
    get_role_column,
)

from utils.data_loader import load_unique_roles


# ============================================================
# UI STYLE
# ============================================================

def apply_skill_gap_style():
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
# GET JOBS FOR SELECTED ROLE
# ============================================================

@st.cache_data
def get_jobs_for_role(df, role_column, selected_role):
    """
    Retrieve actual job postings for the selected normalized role.

    Matching is case-insensitive.
    """

    role_series = (
        df[role_column]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    selected_role_lower = (
        selected_role.strip().lower()
    )

    return df.loc[
        role_series == selected_role_lower
    ].copy()


# ============================================================
# MARKET SKILL ANALYSIS
# ============================================================

@st.cache_data
def calculate_market_skill_demand(role_jobs):
    """
    Calculate how frequently each skill appears across
    job postings for the selected role.

    A skill is counted at most once per job posting.
    """

    skill_counts = {}

    for skills in role_jobs["skills_parsed"]:

        skill_list = get_skill_list(skills)

        unique_skills = set()

        for skill in skill_list:

            normalized = normalize_market_skill(
                skill
            )

            if not normalized:
                continue

            if not is_actionable_skill(
                normalized
            ):
                continue

            unique_skills.add(normalized)

        for skill in unique_skills:

            skill_counts[skill] = (
                skill_counts.get(skill, 0) + 1
            )

    if not skill_counts:

        return pd.DataFrame(
            columns=[
                "skill",
                "job_count",
                "percentage",
            ]
        )

    total_jobs = len(role_jobs)

    skill_df = pd.DataFrame(
        [
            {
                "skill": skill,
                "job_count": count,
                "percentage": (
                    count / total_jobs
                ) * 100,
            }
            for skill, count in skill_counts.items()
        ]
    )

    return (
        skill_df
        .sort_values(
            "percentage",
            ascending=False
        )
        .reset_index(drop=True)
    )


# ============================================================
# CLEAN NATURAL-LANGUAGE ROLE INPUT
# ============================================================

def clean_role_search_input(search_text):
    """
    Convert natural-language career requests into a cleaner
    role-search query.
    """

    if not search_text:
        return ""

    text = (
        str(search_text)
        .strip()
    )

    if not text:
        return ""

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    patterns = [
        r"^i\s+want\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+want\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+want\s+a\s*",
        r"^i\s+want\s+to\s+work\s+as\s+(?:a|an)?\s*",
        r"^i\s+want\s+to\s+work\s+in\s*",
        r"^i\s+would\s+like\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+would\s+like\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+would\s+like\s+to\s+work\s+as\s+(?:a|an)?\s*",
        r"^my\s+goal\s+is\s+to\s+become\s+(?:a|an)?\s*",
        r"^my\s+goal\s+is\s+to\s+be\s+(?:a|an)?\s*",
        r"^i\s+am\s+looking\s+to\s+become\s+(?:a|an)?\s*",
        r"^i\s+am\s+looking\s+for\s+a\s*",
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
# ROLE SEARCH
# ============================================================

def search_roles(
    unique_roles,
    search_text,
    max_results=100,
):
    """
    Search the normalized role list.

    Ranking:

    1. Exact matches
    2. Starts-with matches
    3. Contains matches
    """

    if not search_text:
        return []

    query = (
        search_text
        .strip()
        .lower()
    )

    if not query:
        return []

    exact_matches = []
    starts_with_matches = []
    contains_matches = []

    for role in unique_roles:

        role_text = (
            str(role)
            .strip()
        )

        role_lower = role_text.lower()

        if role_lower == query:

            exact_matches.append(role)

        elif role_lower.startswith(query):

            starts_with_matches.append(role)

        elif query in role_lower:

            contains_matches.append(role)

    results = (
        exact_matches
        + starts_with_matches
        + contains_matches
    )

    return list(
        dict.fromkeys(results)
    )[:max_results]


# ============================================================
# PAGE
# ============================================================

def show_page(df, selected_role=None):

    apply_skill_gap_style()

    st.title("🧠 Job Role Skill Gap Analyzer")

    st.markdown(
        """
        Discover the skills employers are looking for and
        compare them with your current skills to identify
        what you should learn next.
        """
    )

    st.caption(
        "Skill recommendations are based on demand across "
        "job postings for the selected role."
    )

    # ========================================================
    # REQUIRED COLUMNS
    # ========================================================

    if "skills_parsed" not in df.columns:

        st.error(
            "The dataset does not contain the required "
            "'skills_parsed' column."
        )

        return

    # ========================================================
    # ROLE COLUMN
    # ========================================================

    role_column = get_role_column(df)

    if role_column is None:

        st.error(
            "No suitable job-role column was found."
        )

        return

    # ========================================================
    # LOAD UNIQUE ROLES
    # ========================================================

    try:

        unique_roles = load_unique_roles()

    except Exception as e:

        st.error(
            "❌ Could not load the unique job-role list."
        )

        st.code(str(e))

        return

    if not unique_roles:

        st.warning(
            "No specific job roles are available."
        )

        return

    # --------------------------------------------------------
    # Remove broad fallback categories.
    # --------------------------------------------------------

    unique_roles = [
        role
        for role in unique_roles
        if str(role).strip().lower()
        not in {
            "other",
            "other data & ai",
            "other data and ai",
        }
    ]

    # ========================================================
    # TARGET CAREER
    # ========================================================

    st.header("🎯 Choose Your Target Career")

    st.markdown(
        "Search for the job role you want to prepare for."
    )

    st.caption(
        f"{len(unique_roles):,} specific job roles available."
    )

    role_input = st.text_input(
        "Target career",
        value=selected_role if selected_role else "",
        placeholder=(
            "Try: Data Scientist or "
            "I want to become a Data Scientist"
        ),
        help=(
            "Enter a job role or describe the career "
            "you want to pursue."
        ),
        key="skill_gap_target_role",
    )

    # ========================================================
    # ROLE SEARCH
    # ========================================================

    cleaned_role_query = clean_role_search_input(
        role_input
    )

    matching_roles = search_roles(
        unique_roles,
        cleaned_role_query,
        max_results=100,
    )

    selected_target_role = ""

    if role_input.strip():

        if matching_roles:

            st.caption(
                f"Showing {len(matching_roles):,} matching roles."
            )

            role_options = [
                ""
            ] + matching_roles

            default_index = 0

            if selected_role:

                for i, role in enumerate(
                    role_options
                ):

                    if (
                        str(role).strip().lower()
                        ==
                        str(selected_role).strip().lower()
                    ):

                        default_index = i
                        break

            selected_target_role = st.selectbox(
                "Select your target role",
                role_options,
                index=default_index,
                key="skill_gap_target_role_selector",
            )

        else:

            st.warning(
                "No matching job roles found. "
                "Try a shorter or different search."
            )

    else:

        st.info(
            "👆 Start by searching for the career "
            "you want to pursue."
        )

    # ========================================================
    # NOTHING SELECTED
    # ========================================================

    if not selected_target_role:

        return

    # ========================================================
    # SELECTED ROLE
    # ========================================================

    st.success(
        f"🎯 Target role: **{selected_target_role}**"
    )

    # ========================================================
    # USER SKILLS
    # ========================================================

    st.header("💻 Tell Us About Your Skills")

    st.markdown(
        "Enter the skills you already know. "
        "Separate multiple skills with commas."
    )

    user_skills_input = st.text_input(
        "Your current skills",
        placeholder=(
            "Example: Python, SQL, Pandas, "
            "Machine Learning"
        ),
        help=(
            "Enter the skills you already know, "
            "separated by commas."
        ),
        key="skill_gap_user_skills",
    )

    # ========================================================
    # ANALYZE BUTTON
    # ========================================================

    analyze_button = st.button(
        "🔍 Analyze My Skill Gap",
        type="primary",
        use_container_width=True,
    )

    if not analyze_button:

        return

    # ========================================================
    # VALIDATE USER SKILLS
    # ========================================================

    if not user_skills_input.strip():

        st.warning(
            "Please enter at least one skill."
        )

        return

    user_skills = clean_user_skills(
        user_skills_input
    )

    if not user_skills:

        st.warning(
            "No valid skills were detected."
        )

        return

    # ========================================================
    # GET JOBS FOR SELECTED ROLE
    # ========================================================

    role_jobs = get_jobs_for_role(
        df,
        role_column,
        selected_target_role,
    )

    if role_jobs.empty:

        st.warning(
            f"No job postings were found for "
            f"'{selected_target_role}'."
        )

        return

    # ========================================================
    # MARKET SKILLS
    # ========================================================

    skill_df = calculate_market_skill_demand(
        role_jobs
    )

    if skill_df.empty:

        st.warning(
            "No usable skill information was found "
            "for this job role."
        )

        return

    # ========================================================
    # CORE SKILLS
    # ========================================================

    CORE_SKILL_THRESHOLD = 5.0

    core_skills_df = skill_df[
        skill_df["percentage"]
        >= CORE_SKILL_THRESHOLD
    ].copy()

    # ========================================================
    # MATCH USER SKILLS
    # ========================================================

    user_skill_set = set(
        user_skills
    )

    matched_skills = []
    missing_skills = []

    for _, row in core_skills_df.iterrows():

        market_skill = row["skill"]

        normalized_market = (
            normalize_market_skill(
                market_skill
            )
        )

        if normalized_market in user_skill_set:

            matched_skills.append(
                market_skill
            )

        else:

            missing_skills.append(
                {
                    "skill": market_skill,
                    "percentage": row["percentage"],
                    "job_count": row["job_count"],
                }
            )

    # ========================================================
    # COVERAGE
    # ========================================================

    total_core_skills = len(
        core_skills_df
    )

    matched_count = len(
        matched_skills
    )

    if total_core_skills > 0:

        coverage = (
            matched_count
            / total_core_skills
        ) * 100

    else:

        coverage = 0

    # ========================================================
    # RESULTS
    # ========================================================

    st.divider()

    st.header(
        f"📊 {selected_target_role} Skill Analysis"
    )

    st.caption(
        "Here's how your current skills compare with "
        "the skills most frequently requested in the market."
    )

    summary1, summary2, summary3, summary4 = (
        st.columns(4)
    )

    with summary1:

        st.metric(
            "💼 Job Postings",
            f"{len(role_jobs):,}"
        )

    with summary2:

        st.metric(
            "🎯 Core Skills",
            f"{total_core_skills}"
        )

    with summary3:

        st.metric(
            "✅ Skills You Have",
            f"{matched_count}"
        )

    with summary4:

        st.metric(
            "📈 Skill Coverage",
            f"{coverage:.1f}%"
        )

    # ========================================================
    # MATCHED SKILLS
    # ========================================================

    st.subheader(
        "✅ Skills You Already Have"
    )

    st.caption(
        "Core skills from this role that were detected "
        "in your current skill list."
    )

    if matched_skills:

        matched_text = ", ".join(
            sorted(matched_skills)
        )

        st.success(
            matched_text
        )

    else:

        st.info(
            "None of the core market skills were detected "
            "in your current skill list."
        )

    # ========================================================
    # MISSING SKILLS
    # ========================================================

    st.subheader(
        "🚨 Skills You Should Learn"
    )

    st.caption(
        "These are core market skills that were not found "
        "in your current skill list, ranked by employer demand."
    )

    if missing_skills:

        missing_df = pd.DataFrame(
            missing_skills
        )

        missing_df = (
            missing_df
            .sort_values(
                "percentage",
                ascending=False
            )
            .reset_index(drop=True)
        )

        missing_df.index = (
            missing_df.index + 1
        )

        missing_df["Priority"] = (
            missing_df["percentage"]
            .apply(
                lambda x:
                "🔴 High"
                if x >= 20
                else
                "🟠 Medium"
                if x >= 10
                else
                "🟡 Low"
            )
        )

        missing_df["Market Demand"] = (
            missing_df["percentage"]
            .apply(
                lambda x:
                f"{x:.1f}%"
            )
        )

        display_df = missing_df[
            [
                "skill",
                "Market Demand",
                "job_count",
                "Priority",
            ]
        ].copy()

        display_df.columns = [
            "Skill",
            "Job Postings %",
            "Job Count",
            "Priority",
        ]

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=False,
        )

    else:

        st.success(
            "🎉 You already have all the core skills "
            "identified for this role!"
        )

    # ========================================================
    # TOP MARKET SKILLS
    # ========================================================

    st.divider()

    st.header(
        "🔥 Most Demanded Skills for This Role"
    )

    st.caption(
        "Skills ranked by the percentage of job postings "
        "for this role that mention them."
    )

    top_skills = (
        skill_df
        .head(15)
        .copy()
    )

    top_skills["Demand"] = (
        top_skills["percentage"]
        .apply(
            lambda x:
            f"{x:.1f}%"
        )
    )

    top_skills_display = top_skills[
        [
            "skill",
            "Demand",
            "job_count",
        ]
    ].copy()

    top_skills_display.columns = [
        "Skill",
        "Job Postings %",
        "Job Count",
    ]

    st.dataframe(
        top_skills_display,
        use_container_width=True,
        hide_index=True,
    )

    # ========================================================
    # PREPARATION RECOMMENDATION
    # ========================================================

    st.divider()

    st.header(
        "🧭 What Should You Focus On?"
    )

    st.caption(
        "Prioritize skills that appear most consistently "
        "across job postings for your target role."
    )

    if missing_skills:

        high_priority = [
            item["skill"]
            for item in missing_skills
            if item["percentage"] >= 20
        ]

        medium_priority = [
            item["skill"]
            for item in missing_skills
            if 10 <= item["percentage"] < 20
        ]

        if high_priority:

            st.markdown(
                "**🔴 High Priority**"
            )

            st.write(
                ", ".join(high_priority)
            )

        if medium_priority:

            st.markdown(
                "**🟠 Medium Priority**"
            )

            st.write(
                ", ".join(medium_priority)
            )

        st.info(
            "💡 Focus first on skills that appear in a large "
            "percentage of job postings. These skills are "
            "consistently requested by employers for this role."
        )

    else:

        st.success(
            "🎉 Your current skills cover the core skills "
            "identified in the available job postings."
        )

    # ========================================================
    # FOOTER NOTE
    # ========================================================

    st.divider()

    st.caption(
        "💡 **How to use this analysis:** "
        "The skill gap is based on observed demand in the "
        "available job postings. Use it as a market-guided "
        "learning priority, not as a guarantee of hiring outcomes."
    )