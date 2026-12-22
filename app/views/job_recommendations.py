import sys
from pathlib import Path

import streamlit as st


# ============================================================
# PROJECT PATHS
# ============================================================

APP_DIR = Path(__file__).resolve().parent.parent

if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))


# ============================================================
# PROJECT UTILITIES
# ============================================================

from utils.helpers import clean_user_skills


# ============================================================
# RECOMMENDATION ENGINE
# ============================================================

BASE_DIR = APP_DIR.parent
ENGINE_PATH = BASE_DIR / "notebooks"

if str(ENGINE_PATH) not in sys.path:
    sys.path.append(str(ENGINE_PATH))

try:
    from recommendation_engine import recommend_jobs

    ENGINE_AVAILABLE = True
    ENGINE_ERROR = ""

except Exception as e:
    ENGINE_AVAILABLE = False
    ENGINE_ERROR = str(e)


# ============================================================
# PAGE STYLING
# ============================================================

def apply_recommendation_style():
    st.markdown(
        """
        <style>

        /* Main page spacing */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        /* Metric cards */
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

        /* Information boxes */
        div[data-testid="stAlert"] {
            border-radius: 10px;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def format_score(score):
    """
    Safely format a match score.
    """
    try:
        return f"{float(score):.1f}%"
    except Exception:
        return "0.0%"


def get_match_label(
    score,
    experience_score=None,
    matched_skill_count=None,
):
    """
    Convert the numerical match score into an
    easy-to-understand label.

    Experience mismatch is considered so that a job
    requiring substantially more experience is not
    incorrectly presented as a strong overall match.
    """

    try:
        score = float(score)
    except Exception:
        return "Match"

    try:
        experience_score = (
            float(experience_score)
            if experience_score is not None
            else None
        )
    except Exception:
        experience_score = None

    try:
        matched_skill_count = (
            int(matched_skill_count)
            if matched_skill_count is not None
            else None
        )
    except Exception:
        matched_skill_count = None

    if (
        experience_score is not None
        and experience_score <= 25
    ):
        if (
            matched_skill_count is not None
            and matched_skill_count >= 1
        ):
            return "🟡 Skills Match • Experience Gap"

        return "🟠 Experience Gap"

    if (
        experience_score is not None
        and experience_score == 50
        and score >= 65
    ):
        return "🟡 Good Match • Check Experience"

    if score >= 80:
        return "🔥 Excellent Match"

    if score >= 65:
        return "🟢 Strong Match"

    if score >= 50:
        return "🟡 Good Match"

    return "🟠 Partial Match"


def clean_display_value(
    value,
    fallback="Not specified"
):
    """
    Convert missing values into clean display text.
    """

    if value is None:
        return fallback

    try:
        if isinstance(value, float) and value != value:
            return fallback
    except Exception:
        pass

    text = str(value).strip()

    if not text or text.lower() in {
        "nan",
        "none",
        "null",
    }:
        return fallback

    return text


def format_matched_skills(value):
    """
    Convert matched skills into clean display text.
    """

    if isinstance(
        value,
        (list, tuple, set)
    ):
        skills = [
            str(skill).strip()
            for skill in value
            if str(skill).strip()
        ]

        return ", ".join(skills)

    text = clean_display_value(
        value,
        fallback=""
    )

    return text


def get_score_progress(score):
    """
    Return a safe score between 0 and 100
    for Streamlit progress bars.
    """

    try:
        score = float(score)
    except Exception:
        score = 0

    return max(
        0.0,
        min(100.0, score)
    )


def location_matches_preference(
    job_location,
    preferred_location
):
    """
    Determine whether a job matches the user's
    preferred location.
    """

    if not preferred_location:
        return False

    preferred = str(
        preferred_location
    ).strip().lower()

    job_location = clean_display_value(
        job_location,
        fallback=""
    ).lower()

    if not preferred or not job_location:
        return False

    if preferred in job_location:
        return True

    preferred_parts = [
        part.strip()
        for part in preferred.replace(
            "/",
            ","
        ).split(",")
        if part.strip()
    ]

    job_parts = [
        part.strip()
        for part in job_location.replace(
            "/",
            ","
        ).split(",")
        if part.strip()
    ]

    for preferred_part in preferred_parts:
        for job_part in job_parts:
            if (
                preferred_part == job_part
                or preferred_part in job_part
                or job_part in preferred_part
            ):
                return True

    return False


def prioritize_preferred_location(
    recommendations,
    preferred_location
):
    """
    Put jobs from the user's preferred location first.

    Existing match scores are preserved.
    """

    if recommendations is None:
        return recommendations

    if recommendations.empty:
        return recommendations

    if not preferred_location:
        return recommendations

    recommendations = recommendations.copy()

    if "location" in recommendations.columns:
        recommendations["_preferred_location"] = (
            recommendations["location"]
            .apply(
                lambda value:
                location_matches_preference(
                    value,
                    preferred_location
                )
            )
        )

    elif "location_clean" in recommendations.columns:
        recommendations["_preferred_location"] = (
            recommendations["location_clean"]
            .apply(
                lambda value:
                location_matches_preference(
                    value,
                    preferred_location
                )
            )
        )

    else:
        recommendations["_preferred_location"] = False

    if "match_score" in recommendations.columns:
        recommendations = recommendations.sort_values(
            by=[
                "_preferred_location",
                "match_score",
            ],
            ascending=[
                False,
                False,
            ],
            kind="stable",
        )

    else:
        recommendations = recommendations.sort_values(
            by="_preferred_location",
            ascending=False,
            kind="stable",
        )

    recommendations = (
        recommendations
        .reset_index(drop=True)
    )

    return recommendations


def build_experience_warning(
    candidate_experience,
    experience_required,
    experience_score
):
    """
    Create a clear user-facing warning when the job's
    experience requirement is higher than the candidate's.
    """

    try:
        candidate_experience = float(
            candidate_experience
        )
    except Exception:
        return ""

    try:
        experience_score = float(
            experience_score
        )
    except Exception:
        return ""

    if not experience_required:
        return ""

    if experience_score > 50:
        return ""

    required_text = clean_display_value(
        experience_required,
        fallback=""
    )

    if not required_text:
        return ""

    if experience_score <= 25:
        return (
            f"⚠️ **Experience gap:** this role lists "
            f"**{required_text}** of experience, while your "
            f"profile has **{candidate_experience:g} years**."
        )

    if experience_score == 50:
        return (
            f"ℹ️ **Experience note:** this role lists "
            f"**{required_text}** of experience. Your profile "
            f"has **{candidate_experience:g} years**."
        )

    return ""


# ============================================================
# PAGE
# ============================================================

def show_page(df):

    apply_recommendation_style()

    # ========================================================
    # PAGE HEADER
    # ========================================================

    st.title("🎯 Find Your Best Jobs")

    st.markdown(
        """
        Find job opportunities that best match your **skills,
        experience, career field, location, salary expectations,
        and work preferences**.
        """
    )

    st.caption(
        "Recommendations are generated using the project's "
        "job-matching engine."
    )

    st.divider()

    # ========================================================
    # ENGINE CHECK
    # ========================================================

    if not ENGINE_AVAILABLE:
        st.error(
            "❌ Recommendation engine could not be loaded."
        )

        st.code(
            ENGINE_ERROR
        )

        return

    # ========================================================
    # PROFILE SECTION
    # ========================================================

    st.header("👤 Build Your Job Search Profile")

    st.markdown(
        "Tell us what you know and what you want from your next job."
    )

    # ========================================================
    # SKILLS
    # ========================================================

    skills_input = st.text_input(
        "💻 Your Skills",
        placeholder=(
            "Example: Python, SQL, Pandas, "
            "Machine Learning, Power BI"
        ),
        help=(
            "Enter the skills you already know, "
            "separated by commas."
        ),
        key="recommendation_skills",
    )

    # ========================================================
    # JOB FIELD + LOCATION
    # ========================================================

    col1, col2 = st.columns(2)

    with col1:

        job_field_options = [
            "Any Field"
        ]

        if "job_field" in df.columns:

            fields = (
                df["job_field"]
                .dropna()
                .astype(str)
                .str.strip()
            )

            fields = [
                field
                for field in fields.unique()
                if field
                and field.lower() != "nan"
            ]

            fields = sorted(fields)

            job_field_options.extend(fields)

        selected_job_field = st.selectbox(
            "🎯 Job Field",
            job_field_options,
            key="recommendation_job_field",
        )

    with col2:

        location_input = st.text_input(
            "📍 Preferred Location",
            placeholder="Example: Ahmedabad",
            help=(
                "Leave blank if you are open to "
                "jobs in any location."
            ),
            key="recommendation_location",
        )

    # ========================================================
    # EXPERIENCE + WORK MODE
    # ========================================================

    col3, col4 = st.columns(2)

    with col3:

        experience = st.number_input(
            "🧑‍💼 Years of Experience",
            min_value=0,
            max_value=30,
            value=0,
            step=1,
            help=(
                "Enter your current years of professional "
                "experience. Use 0 if you are a fresher."
            ),
            key="recommendation_experience",
        )

    with col4:

        work_mode = st.selectbox(
            "🏠 Preferred Work Mode",
            [
                "Any",
                "Work From Home",
                "Remote",
                "Hybrid",
                "Office",
                "On-site",
                "Onsite",
            ],
            key="recommendation_work_mode",
        )

    # ========================================================
    # SALARY + NUMBER OF JOBS
    # ========================================================

    col5, col6 = st.columns(2)

    with col5:

        minimum_salary_lpa = st.number_input(
            "💰 Minimum Salary Expectation (LPA)",
            min_value=0.0,
            max_value=100.0,
            value=0.0,
            step=0.5,
            help=(
                "Enter 0 if you do not want salary "
                "to influence your recommendations."
            ),
            key="recommendation_salary",
        )

    with col6:

        number_of_jobs = st.slider(
            "📋 Number of Recommendations",
            min_value=5,
            max_value=20,
            value=10,
            key="recommendation_count",
        )

    st.divider()

    # ========================================================
    # FIND JOBS BUTTON
    # ========================================================

    find_jobs = st.button(
        "🔎 Find My Best Jobs",
        type="primary",
        use_container_width=True,
    )

    if not find_jobs:
        st.info(
            "👆 Enter your skills and preferences above "
            "to discover matching jobs."
        )

        return

    # ========================================================
    # VALIDATE SKILLS
    # ========================================================

    if not skills_input.strip():
        st.warning(
            "Please enter at least one skill."
        )

        return

    candidate_skills = clean_user_skills(
        skills_input
    )

    if not candidate_skills:
        st.warning(
            "No valid skills were detected. "
            "Please check your input."
        )

        return

    # ========================================================
    # PREPARE INPUT VALUES
    # ========================================================

    candidate_location = (
        location_input.strip()
        if location_input.strip()
        else None
    )

    candidate_work_mode = (
        None
        if work_mode == "Any"
        else work_mode
    )

    candidate_job_field = (
        None
        if selected_job_field == "Any Field"
        else selected_job_field
    )

    candidate_salary = (
        minimum_salary_lpa
        if minimum_salary_lpa > 0
        else None
    )

    # ========================================================
    # SEARCH SUMMARY
    # ========================================================

    st.header("🔎 Your Search Profile")

    st.caption(
        "These are the preferences used to generate your recommendations."
    )

    profile_col1, profile_col2, profile_col3 = st.columns(3)

    with profile_col1:

        st.markdown("**💻 Skills**")

        st.write(
            ", ".join(candidate_skills)
        )

    with profile_col2:

        st.markdown("**🎯 Job Field**")

        st.write(
            selected_job_field
        )

    with profile_col3:

        st.markdown("**📍 Location**")

        st.write(
            location_input
            if location_input
            else "Any location"
        )

    profile_col4, profile_col5, profile_col6 = st.columns(3)

    with profile_col4:

        st.markdown("**🧑‍💼 Experience**")

        st.write(
            f"{experience} years"
        )

    with profile_col5:

        st.markdown("**🏠 Work Mode**")

        st.write(
            work_mode
        )

    with profile_col6:

        st.markdown("**💰 Minimum Salary**")

        if minimum_salary_lpa > 0:

            st.write(
                f"₹{minimum_salary_lpa:.1f} LPA"
            )

        else:

            st.write(
                "No minimum"
            )

    st.divider()

    # ========================================================
    # RUN RECOMMENDATION ENGINE
    # ========================================================

    with st.spinner(
        "🔍 Analyzing job postings and finding your best matches..."
    ):

        try:

            recommendations = recommend_jobs(
                data=df,
                candidate_skills=candidate_skills,
                candidate_location=candidate_location,
                candidate_work_mode=candidate_work_mode,
                candidate_min_salary_lpa=candidate_salary,
                candidate_experience=experience,
                job_field=candidate_job_field,
                min_matched_skills=1,
                n_jobs=number_of_jobs,
            )

        except Exception as e:

            st.error(
                "❌ Something went wrong while generating "
                "recommendations."
            )

            st.code(
                str(e)
            )

            return

    # ========================================================
    # NO RESULTS
    # ========================================================

    if recommendations is None:

        st.warning(
            "No recommendations were returned."
        )

        return

    if recommendations.empty:

        st.warning(
            "No matching jobs were found."
        )

        st.info(
            """
            Try one or more of these:

            • Add more skills
            • Remove the location preference
            • Lower the minimum salary
            • Select Any Work Mode
            • Select Any Field
            """
        )

        return

    # ========================================================
    # PREFERRED LOCATION PRIORITY
    # ========================================================

    recommendations = prioritize_preferred_location(
        recommendations,
        candidate_location,
    )

    # ========================================================
    # LOCATION RESULT COUNTS
    # ========================================================

    preferred_location_count = 0
    other_location_count = 0

    if candidate_location:

        if "_preferred_location" in recommendations.columns:

            preferred_location_count = int(
                recommendations["_preferred_location"].sum()
            )

            other_location_count = (
                len(recommendations)
                - preferred_location_count
            )

    # ========================================================
    # RESULTS SUMMARY
    # ========================================================

    st.header("📊 Your Recommendation Results")

    try:

        highest_match_score = float(
            recommendations["match_score"].max()
        )

        average_score = float(
            recommendations["match_score"].mean()
        )

    except Exception:

        highest_match_score = 0
        average_score = 0

    total_recommendations = len(
        recommendations
    )

    summary_col1, summary_col2, summary_col3 = st.columns(3)

    with summary_col1:

        st.metric(
            "🏆 Highest Match",
            format_score(highest_match_score),
        )

    with summary_col2:

        st.metric(
            "📊 Average Match",
            format_score(average_score),
        )

    with summary_col3:

        st.metric(
            "💼 Jobs Found",
            f"{total_recommendations:,}",
        )

    # ========================================================
    # LOCATION PRIORITY MESSAGE
    # ========================================================

    if candidate_location:

        if preferred_location_count > 0:

            st.success(
                f"📍 **{preferred_location_count}** "
                f"recommendation(s) match your preferred "
                f"location: **{candidate_location}**."
            )

            if other_location_count > 0:

                st.caption(
                    f"🌎 {other_location_count} additional "
                    f"strong match(es) from other locations "
                    f"are shown after your preferred location."
                )

        else:

            st.warning(
                f"📍 No strong matches were found in "
                f"**{candidate_location}**. Showing the best "
                f"available matches from other locations."
            )

    # ========================================================
    # TOP RECOMMENDATION
    # ========================================================

    best_job = recommendations.iloc[0]

    best_title = clean_display_value(
        best_job.get(
            "title",
            "Job Title Not Available"
        ),
        "Job Title Not Available",
    )

    best_company = clean_display_value(
        best_job.get(
            "company",
            best_job.get(
                "companyName",
                "Company Not Available"
            )
        ),
        "Company Not Available",
    )

    best_match_score = best_job.get(
        "match_score",
        0
    )

    best_experience_score = best_job.get(
        "experience_score",
        0
    )

    best_matched_skill_count = best_job.get(
        "matched_skill_count",
        0
    )

    best_match_label = get_match_label(
        best_match_score,
        best_experience_score,
        best_matched_skill_count,
    )

    st.subheader(
        "🏆 Top Preferred-Location Recommendation"
        if candidate_location and preferred_location_count > 0
        else "🏆 Top Recommendation"
    )

    st.success(
        f"**{best_title}** at **{best_company}**"
    )

    highlight_col1, highlight_col2 = st.columns(2)

    with highlight_col1:

        st.metric(
            "Match Score",
            format_score(best_match_score)
        )

    with highlight_col2:

        st.write("**Recommendation Strength**")
        st.write(best_match_label)

    st.progress(
        get_score_progress(best_match_score) / 100
    )

    if float(best_experience_score) <= 25:

        st.warning(
            "⚠️ The top recommendation has an "
            "**experience gap** based on your current "
            "profile. Review the experience requirement "
            "before applying."
        )

    if candidate_location and preferred_location_count > 0:

        st.caption(
            "This recommendation is shown first because it "
            "matches your preferred location. Match scores "
            "represent overall profile fit."
        )

    else:

        st.caption(
            "This recommendation is the highest-ranked result "
            "after applying your selected preferences."
        )

    st.divider()

    # ========================================================
    # RECOMMENDED JOBS
    # ========================================================

    st.header("💼 Recommended Jobs")

    st.caption(
        "Jobs are ordered by match score, with your preferred "
        "location prioritized when one is provided."
    )

    for rank, (_, job) in enumerate(
        recommendations.iterrows(),
        start=1,
    ):

        # ====================================================
        # BASIC JOB DATA
        # ====================================================

        title = clean_display_value(
            job.get(
                "title",
                "Job Title Not Available"
            ),
            "Job Title Not Available",
        )

        company = clean_display_value(
            job.get(
                "company",
                job.get(
                    "companyName",
                    "Company Not Available"
                )
            ),
            "Company Not Available",
        )

        location = clean_display_value(
            job.get(
                "location",
                "Location Not Available"
            ),
            "Location Not Available",
        )

        job_work_mode = clean_display_value(
            job.get(
                "work_mode",
                "Not specified"
            ),
            "Not specified",
        )

        salary = clean_display_value(
            job.get(
                "salary",
                "Not disclosed"
            ),
            "Not disclosed",
        )

        experience_required = clean_display_value(
            job.get(
                "experience",
                "Not specified"
            ),
            "Not specified",
        )

        match_score = job.get(
            "match_score",
            0,
        )

        matched_skills = job.get(
            "matched_skills",
            "",
        )

        matched_skill_count = job.get(
            "matched_skill_count",
            0,
        )

        skill_score = job.get(
            "skill_score",
            0,
        )

        experience_score = job.get(
            "experience_score",
            0,
        )

        location_score = job.get(
            "location_score",
            0,
        )

        salary_score = job.get(
            "salary_score",
            0,
        )

        work_mode_score = job.get(
            "work_mode_score",
            0,
        )

        explanation = clean_display_value(
            job.get(
                "match_explanation",
                "",
            ),
            "",
        )

        # ====================================================
        # LOCATION STATUS
        # ====================================================

        is_preferred_location = False

        if candidate_location:

            is_preferred_location = (
                location_matches_preference(
                    location,
                    candidate_location,
                )
            )

        # ====================================================
        # MATCH LABEL
        # ====================================================

        match_label = get_match_label(
            match_score,
            experience_score,
            matched_skill_count,
        )

        # ====================================================
        # EXPERIENCE WARNING
        # ====================================================

        experience_warning = build_experience_warning(
            experience,
            experience_required,
            experience_score,
        )

        # ====================================================
        # JOB CARD
        # ====================================================

        with st.container(border=True):

            # ------------------------------------------------
            # TOP CARD ROW
            # ------------------------------------------------

            title_col, score_col = st.columns(
                [4, 1]
            )

            with title_col:

                st.markdown(
                    f"### #{rank} — {title}"
                )

                st.write(
                    f"🏢 **{company}**"
                )

            with score_col:

                st.metric(
                    "Match",
                    format_score(match_score),
                )

            # ------------------------------------------------
            # STATUS
            # ------------------------------------------------

            status_col1, status_col2 = st.columns(2)

            with status_col1:

                st.caption(
                    match_label
                )

            with status_col2:

                if candidate_location:

                    if is_preferred_location:

                        st.caption(
                            f"📍 Preferred: {candidate_location}"
                        )

                    else:

                        st.caption(
                            "🌎 Other Location"
                        )

            # ------------------------------------------------
            # MATCH PROGRESS
            # ------------------------------------------------

            st.progress(
                get_score_progress(match_score) / 100
            )

            # ------------------------------------------------
            # JOB INFORMATION
            # ------------------------------------------------

            info1, info2, info3, info4 = st.columns(4)

            with info1:

                st.markdown(
                    "**📍 Location**"
                )

                st.write(
                    location
                )

            with info2:

                st.markdown(
                    "**🏠 Work Mode**"
                )

                st.write(
                    job_work_mode
                )

            with info3:

                st.markdown(
                    "**💰 Salary**"
                )

                st.write(
                    salary
                )

            with info4:

                st.markdown(
                    "**🧑‍💼 Experience**"
                )

                st.write(
                    experience_required
                )

            # ------------------------------------------------
            # EXPERIENCE WARNING
            # ------------------------------------------------

            if experience_warning:

                st.warning(
                    experience_warning
                )

            st.divider()

            # ------------------------------------------------
            # MATCHED SKILLS
            # ------------------------------------------------

            st.markdown(
                f"**✅ Matched Skills "
                f"({matched_skill_count})**"
            )

            matched_text = format_matched_skills(
                matched_skills
            )

            if matched_text:

                st.success(
                    matched_text
                )

            else:

                st.info(
                    "No matched skills listed."
                )

            # ------------------------------------------------
            # SCORE BREAKDOWN
            # ------------------------------------------------

            with st.expander(
                "📈 View Match Breakdown"
            ):

                st.caption(
                    "These scores show how well the job aligns "
                    "with different parts of your profile."
                )

                breakdown_col1, breakdown_col2 = (
                    st.columns(2)
                )

                with breakdown_col1:

                    st.markdown(
                        "**💻 Skills Compatibility**"
                    )

                    st.progress(
                        get_score_progress(
                            skill_score
                        ) / 100
                    )

                    st.caption(
                        format_score(skill_score)
                    )

                    st.markdown(
                        "**🧑‍💼 Experience Compatibility**"
                    )

                    st.progress(
                        get_score_progress(
                            experience_score
                        ) / 100
                    )

                    st.caption(
                        format_score(experience_score)
                    )

                    st.markdown(
                        "**📍 Location Compatibility**"
                    )

                    st.progress(
                        get_score_progress(
                            location_score
                        ) / 100
                    )

                    st.caption(
                        format_score(location_score)
                    )

                with breakdown_col2:

                    st.markdown(
                        "**💰 Salary Compatibility**"
                    )

                    st.progress(
                        get_score_progress(
                            salary_score
                        ) / 100
                    )

                    st.caption(
                        format_score(salary_score)
                    )

                    st.markdown(
                        "**🏠 Work Mode Compatibility**"
                    )

                    st.progress(
                        get_score_progress(
                            work_mode_score
                        ) / 100
                    )

                    st.caption(
                        format_score(work_mode_score)
                    )

            # ------------------------------------------------
            # MATCH EXPLANATION
            # ------------------------------------------------

            if explanation:

                st.info(
                    f"💡 {explanation}"
                )

    # ========================================================
    # FOOTER NOTE
    # ========================================================

    st.divider()

    st.caption(
        "💡 **How to use these results:** "
        "Match scores are decision-support signals based on "
        "the preferences you entered. Review the individual "
        "skills, experience, location, salary, and work-mode "
        "details before applying."
    )