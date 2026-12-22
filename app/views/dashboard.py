import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# PROJECT PATH SETUP
# ============================================================

APP_DIR = Path(__file__).resolve().parent.parent

if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))


# ============================================================
# PROJECT UTILITIES
# ============================================================

from utils.helpers import get_skill_list, get_role_column


# ============================================================
# DASHBOARD STYLING
# ============================================================

def apply_dashboard_style():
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

        /* Section headings */
        h1 {
            margin-bottom: 0.5rem;
        }

        h2 {
            margin-top: 1.5rem;
            margin-bottom: 0.75rem;
        }

        h3 {
            margin-top: 0.75rem;
            margin-bottom: 0.5rem;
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

def clean_text_series(series):
    """
    Clean a text column for counting and visualization.
    """
    cleaned = (
        series
        .dropna()
        .astype(str)
        .str.strip()
    )

    cleaned = cleaned[
        (cleaned != "")
        & (
            ~cleaned.str.lower().isin(
                {
                    "nan",
                    "none",
                    "null",
                    "not disclosed"
                }
            )
        )
    ]

    return cleaned


def build_skill_demand(df):
    """
    Count how many job postings mention each skill.
    """
    skill_counter = {}

    if "skills_parsed" not in df.columns:
        return pd.DataFrame(
            columns=["Skill", "Job Postings"]
        )

    for skills in df["skills_parsed"]:

        skill_list = get_skill_list(skills)

        for skill in skill_list:

            skill = str(skill).strip()

            if not skill:
                continue

            if skill.lower() in {
                "nan",
                "none",
                "null",
                "not disclosed"
            }:
                continue

            skill_counter[skill] = (
                skill_counter.get(skill, 0) + 1
            )

    if not skill_counter:
        return pd.DataFrame(
            columns=[
                "Skill",
                "Job Postings"
            ]
        )

    skill_df = pd.DataFrame(
        list(skill_counter.items()),
        columns=[
            "Skill",
            "Job Postings"
        ]
    )

    return (
        skill_df
        .sort_values(
            "Job Postings",
            ascending=False
        )
        .reset_index(drop=True)
    )


def prepare_salary_data(df):
    """
    Prepare salary data using the same rules used throughout
    the Job Market Intelligence application.
    """
    if "averageSalary" not in df.columns:
        return pd.DataFrame()

    salary_df = df.copy()

    salary_df["averageSalary"] = pd.to_numeric(
        salary_df["averageSalary"],
        errors="coerce"
    )

    salary_df = salary_df[
        salary_df["averageSalary"].notna()
    ]

    salary_df = salary_df[
        salary_df["averageSalary"] >= 50000
    ]

    if salary_df.empty:
        return salary_df

    salary_upper_limit = salary_df[
        "averageSalary"
    ].quantile(0.99)

    salary_df = salary_df[
        salary_df["averageSalary"] <= salary_upper_limit
    ]

    salary_df = salary_df[
        salary_df["averageSalary"] <= 4500000
    ]

    return salary_df


def format_lpa(value):
    """
    Convert annual salary in rupees to LPA.
    """
    return f"₹{value / 100000:.1f} LPA"


# ============================================================
# PAGE FUNCTION
# ============================================================

def show_page(df):
    """
    Display the Market Overview dashboard.
    """

    apply_dashboard_style()

    # ========================================================
    # PAGE HEADER
    # ========================================================

    st.title("📊 Indian Job Market Overview")

    st.markdown(
        """
        Explore the Indian job market through **job demand,
        popular roles, in-demand skills, salary patterns,
        hiring locations, and work-mode trends**.
        """
    )

    st.caption(
        "Based on the processed Indian job-market dataset."
    )

    st.divider()

    # ========================================================
    # MARKET SNAPSHOT
    # ========================================================

    total_jobs = len(df)

    if "companyName" in df.columns:
        total_companies = (
            clean_text_series(
                df["companyName"]
            ).nunique()
        )
    else:
        total_companies = 0

    if "location_clean" in df.columns:
        total_locations = (
            clean_text_series(
                df["location_clean"]
            ).nunique()
        )
    else:
        total_locations = 0

    role_column = get_role_column(df)

    if role_column:
        total_roles = (
            clean_text_series(
                df[role_column]
            ).nunique()
        )
    else:
        total_roles = 0

    st.subheader("📌 Market Snapshot")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "💼 Job Postings",
        f"{total_jobs:,}"
    )

    col2.metric(
        "🏢 Companies",
        f"{total_companies:,}"
    )

    col3.metric(
        "📍 Locations",
        f"{total_locations:,}"
    )

    col4.metric(
        "🎯 Unique Roles",
        f"{total_roles:,}"
    )

    st.caption(
        "A high-level snapshot of the processed job-market dataset."
    )

    st.divider()

    # ========================================================
    # MARKET DEMAND
    # ========================================================

    st.header("🔥 Market Demand")

    st.markdown(
        "See which job roles and skills appear most frequently "
        "across the dataset."
    )

    demand_col1, demand_col2 = st.columns(2)

    # ========================================================
    # TOP JOB ROLES
    # ========================================================

    with demand_col1:

        st.subheader("🎯 Most Common Job Roles")

        if role_column:

            role_counts = (
                clean_text_series(
                    df[role_column]
                )
                .value_counts()
                .head(10)
            )

            if not role_counts.empty:

                role_df = (
                    role_counts
                    .reset_index()
                )

                role_df.columns = [
                    "Job Role",
                    "Job Postings"
                ]

                fig_roles = px.bar(
                    role_df.sort_values(
                        "Job Postings"
                    ),
                    x="Job Postings",
                    y="Job Role",
                    orientation="h"
                )

                fig_roles.update_layout(
                    height=470,
                    margin=dict(
                        l=10,
                        r=10,
                        t=20,
                        b=20
                    ),
                    showlegend=False,
                    xaxis_title="Job Postings",
                    yaxis_title=""
                )

                fig_roles.update_traces(
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "Job Postings: %{x:,}"
                        "<extra></extra>"
                    )
                )

                st.plotly_chart(
                    fig_roles,
                    use_container_width=True
                )

            else:
                st.info(
                    "No job-role data is available."
                )

        else:
            st.info(
                "No job-role column is available."
            )

    # ========================================================
    # TOP SKILLS
    # ========================================================

    with demand_col2:

        st.subheader("🧠 Most Demanded Skills")

        skill_df = build_skill_demand(df)

        if not skill_df.empty:

            top_skill_df = skill_df.head(10)

            fig_skills = px.bar(
                top_skill_df.sort_values(
                    "Job Postings"
                ),
                x="Job Postings",
                y="Skill",
                orientation="h"
            )

            fig_skills.update_layout(
                height=470,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=20
                ),
                showlegend=False,
                xaxis_title="Job Postings",
                yaxis_title=""
            )

            fig_skills.update_traces(
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Job Postings: %{x:,}"
                    "<extra></extra>"
                )
            )

            st.plotly_chart(
                fig_skills,
                use_container_width=True
            )

            top_skill = top_skill_df.iloc[0]

            st.info(
                f"💡 **Market signal:** "
                f"{top_skill['Skill']} appears in "
                f"**{int(top_skill['Job Postings']):,} "
                f"job postings**, making it one of the "
                f"strongest skill-demand signals in this dataset."
            )

        else:
            st.info(
                "No parsed skill data is available."
            )

    st.divider()

    # ========================================================
    # SALARY INTELLIGENCE
    # ========================================================

    st.header("💰 Salary Intelligence")

    st.markdown(
        "Understand salary levels using disclosed salary records "
        "after removing unusually small and extreme values."
    )

    salary_df = prepare_salary_data(df)

    if not salary_df.empty:

        salary_values = salary_df["averageSalary"]

        salary_count = len(salary_df)
        salary_mean = salary_values.mean()
        salary_median = salary_values.median()
        salary_q25 = salary_values.quantile(0.25)
        salary_q75 = salary_values.quantile(0.75)
        salary_min = salary_values.min()
        salary_max = salary_values.max()

        s1, s2, s3, s4 = st.columns(4)

        s1.metric(
            "Salary Records",
            f"{salary_count:,}"
        )

        s2.metric(
            "Average Salary",
            format_lpa(salary_mean)
        )

        s3.metric(
            "Median Salary",
            format_lpa(salary_median)
        )

        s4.metric(
            "75th Percentile",
            format_lpa(salary_q75)
        )

        st.caption(
            "Salary statistics use disclosed average salaries "
            "of at least ₹50,000 and exclude extreme values above "
            "the 99th percentile / ₹45 lakh."
        )

        salary_col1, salary_col2 = st.columns(2)

        # ====================================================
        # SALARY DISTRIBUTION
        # ====================================================

        with salary_col1:

            st.subheader("📈 Salary Distribution")

            fig_salary = px.histogram(
                salary_df,
                x="averageSalary",
                nbins=40
            )

            fig_salary.update_xaxes(
                title="Annual Salary",
                tickprefix="₹"
            )

            fig_salary.update_yaxes(
                title="Job Postings"
            )

            fig_salary.update_layout(
                height=430,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=20
                )
            )

            fig_salary.update_traces(
                hovertemplate=(
                    "Salary: ₹%{x:,.0f}<br>"
                    "Job Postings: %{y:,}"
                    "<extra></extra>"
                )
            )

            st.plotly_chart(
                fig_salary,
                use_container_width=True
            )

        # ====================================================
        # SALARY STATISTICS
        # ====================================================

        with salary_col2:

            st.subheader("📊 Salary Statistics")

            salary_summary = pd.DataFrame(
                {
                    "Statistic": [
                        "Lowest",
                        "25th Percentile",
                        "Median",
                        "Average",
                        "75th Percentile",
                        "Highest"
                    ],
                    "Salary": [
                        salary_min,
                        salary_q25,
                        salary_median,
                        salary_mean,
                        salary_q75,
                        salary_max
                    ]
                }
            )

            fig_salary_range = px.bar(
                salary_summary,
                x="Statistic",
                y="Salary"
            )

            fig_salary_range.update_yaxes(
                title="Annual Salary",
                tickprefix="₹"
            )

            fig_salary_range.update_layout(
                height=430,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=20
                )
            )

            fig_salary_range.update_traces(
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Salary: ₹%{y:,.0f}"
                    "<extra></extra>"
                )
            )

            st.plotly_chart(
                fig_salary_range,
                use_container_width=True
            )

    else:
        st.info(
            "No usable salary data is available."
        )

    st.divider()

    # ========================================================
    # LOCATION + WORK MODE
    # ========================================================

    st.header("📍 Where Are the Jobs?")

    st.markdown(
        "Explore the main hiring locations and the work arrangements "
        "reported in the dataset."
    )

    location_col, work_col = st.columns(2)

    # ========================================================
    # TOP LOCATIONS
    # ========================================================

    with location_col:

        st.subheader("🏙️ Top Hiring Locations")

        if "location_clean" in df.columns:

            location_counts = (
                clean_text_series(
                    df["location_clean"]
                )
                .value_counts()
                .head(10)
            )

            if not location_counts.empty:

                location_df = (
                    location_counts
                    .reset_index()
                )

                location_df.columns = [
                    "Location",
                    "Job Postings"
                ]

                fig_locations = px.bar(
                    location_df.sort_values(
                        "Job Postings"
                    ),
                    x="Job Postings",
                    y="Location",
                    orientation="h"
                )

                fig_locations.update_layout(
                    height=470,
                    margin=dict(
                        l=10,
                        r=10,
                        t=20,
                        b=20
                    ),
                    showlegend=False,
                    xaxis_title="Job Postings",
                    yaxis_title=""
                )

                fig_locations.update_traces(
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "Job Postings: %{x:,}"
                        "<extra></extra>"
                    )
                )

                st.plotly_chart(
                    fig_locations,
                    use_container_width=True
                )

                top_location = location_df.iloc[
                    location_df["Job Postings"].argmax()
                ]

                st.info(
                    f"💡 **Hiring hotspot:** "
                    f"{top_location['Location']} has "
                    f"**{int(top_location['Job Postings']):,} "
                    f"job postings** in the dataset."
                )

            else:
                st.info(
                    "No location data is available."
                )

        else:
            st.info(
                "Location information is not available."
            )

    # ========================================================
    # WORK MODE
    # ========================================================

    with work_col:

        st.subheader("🏠 Work Mode Distribution")

        if "work_mode" in df.columns:

            work_mode_series = (
                df["work_mode"]
                .fillna("Not specified")
                .astype(str)
                .str.strip()
            )

            work_mode_series = work_mode_series.replace(
                {
                    "": "Not specified",
                    "nan": "Not specified",
                    "None": "Not specified",
                    "null": "Not specified"
                }
            )

            work_mode_counts = (
                work_mode_series
                .value_counts()
            )

            work_mode_df = (
                work_mode_counts
                .reset_index()
            )

            work_mode_df.columns = [
                "Work Mode",
                "Job Postings"
            ]

            fig_work_mode = px.pie(
                work_mode_df,
                names="Work Mode",
                values="Job Postings",
                hole=0.45
            )

            fig_work_mode.update_layout(
                height=470,
                margin=dict(
                    l=10,
                    r=10,
                    t=20,
                    b=20
                )
            )

            fig_work_mode.update_traces(
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Job Postings: %{value:,}<br>"
                    "Share: %{percent}"
                    "<extra></extra>"
                )
            )

            st.plotly_chart(
                fig_work_mode,
                use_container_width=True
            )

            # ------------------------------------------------
            # WORK MODE INSIGHT
            # ------------------------------------------------

            specified_modes = work_mode_counts[
                ~work_mode_counts.index.str.lower().isin(
                    {
                        "not specified",
                        "unknown"
                    }
                )
            ]

            total_postings = len(df)

            unspecified_count = work_mode_counts[
                work_mode_counts.index.str.lower().isin(
                    {
                        "not specified",
                        "unknown"
                    }
                )
            ].sum()

            unspecified_percentage = (
                (unspecified_count / total_postings) * 100
                if total_postings
                else 0
            )

            if not specified_modes.empty:

                top_specified_mode = (
                    specified_modes
                    .idxmax()
                )

                top_specified_count = (
                    specified_modes
                    .max()
                )

                st.info(
                    f"💡 **Work-mode insight:** Among postings "
                    f"that specify a work arrangement, "
                    f"**{top_specified_mode}** is the most common "
                    f"option with **{int(top_specified_count):,} "
                    f"postings**. Work mode is not specified for "
                    f"**{unspecified_percentage:.1f}%** of postings."
                )

            else:

                st.info(
                    f"💡 **Work-mode insight:** Work mode is not "
                    f"specified for **{unspecified_percentage:.1f}%** "
                    f"of postings in the dataset."
                )

        else:
            st.info(
                "Work-mode information is not available."
            )

    st.divider()

    # ========================================================
    # DATA QUALITY
    # ========================================================

    st.header("🔎 Data Quality")

    st.markdown(
        "A quick view of missing information in the processed dataset."
    )

    missing_salary = 0
    missing_location = 0
    missing_skills = 0

    if "averageSalary" in df.columns:

        missing_salary = (
            df["averageSalary"]
            .isna()
            .sum()
        )

    if "location_clean" in df.columns:

        missing_location = (
            df["location_clean"]
            .isna()
            .sum()
        )

    if "skills_parsed" in df.columns:

        missing_skills = (
            df["skills_parsed"]
            .apply(
                lambda x: len(
                    get_skill_list(x)
                ) == 0
            )
            .sum()
        )

    quality_col1, quality_col2, quality_col3 = st.columns(3)

    quality_col1.metric(
        "Missing Salary",
        f"{missing_salary:,}"
    )

    quality_col2.metric(
        "Missing Location",
        f"{missing_location:,}"
    )

    quality_col3.metric(
        "Missing Skills",
        f"{missing_skills:,}"
    )

    # ========================================================
    # DATA COMPLETENESS
    # ========================================================

    salary_completeness = (
        100 * (1 - missing_salary / total_jobs)
        if total_jobs
        else 0
    )

    location_completeness = (
        100 * (1 - missing_location / total_jobs)
        if total_jobs
        else 0
    )

    skills_completeness = (
        100 * (1 - missing_skills / total_jobs)
        if total_jobs
        else 0
    )

    completeness_df = pd.DataFrame(
        {
            "Field": [
                "Salary",
                "Location",
                "Skills"
            ],
            "Completeness": [
                salary_completeness,
                location_completeness,
                skills_completeness
            ]
        }
    )

    fig_quality = px.bar(
        completeness_df,
        x="Field",
        y="Completeness"
    )

    fig_quality.update_yaxes(
        title="Completeness (%)",
        range=[0, 100]
    )

    fig_quality.update_xaxes(
        title=""
    )

    fig_quality.update_layout(
        height=360,
        margin=dict(
            l=10,
            r=10,
            t=20,
            b=20
        )
    )

    fig_quality.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Completeness: %{y:.1f}%"
            "<extra></extra>"
        )
    )

    st.plotly_chart(
        fig_quality,
        use_container_width=True
    )

    st.caption(
        "Data completeness is calculated from the processed "
        "dataset. Missing or unavailable values are not treated "
        "as valid observations."
    )

    # ========================================================
    # DASHBOARD FOOTER
    # ========================================================

    st.divider()

    st.caption(
        "📌 **About this dashboard:** "
        "The Market Overview summarizes patterns in the processed "
        "Indian job-market dataset. Salary statistics are filtered "
        "to reduce distortion from missing, unusually small, or "
        "extreme salary values."
    )