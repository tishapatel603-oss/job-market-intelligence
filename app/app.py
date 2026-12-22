import sys
from pathlib import Path

import streamlit as st


# ============================================================
# PATH SETUP
# ============================================================

APP_DIR = Path(__file__).resolve().parent

if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))


# ============================================================
# PROJECT MODULES
# ============================================================

from utils.data_loader import load_data

from views.dashboard import show_page as show_dashboard
from views.job_recommendations import (
    show_page as show_job_recommendations
)
from views.job_role_skill_gap import (
    show_page as show_job_role_skill_gap
)
from views.job_role_explorer import (
    show_page as show_job_role_explorer
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# LOAD PROCESSED DATA
# ============================================================

try:
    df = load_data()

except Exception as e:
    st.error("❌ Could not load the processed dataset.")
    st.code(str(e))
    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("🎯 Job Market Intelligence")

st.sidebar.caption(
    "Job Market • Skills • Career Insights"
)

st.sidebar.divider()


# ============================================================
# NAVIGATION
# ============================================================

page = st.sidebar.radio(
    "Navigate",
    [
        "📊 Market Overview",
        "🎯 Find Best Jobs",
        "🧠 Skill Gap Analyzer",
        "🧭 Job Role Explorer"
    ]
)


st.sidebar.divider()


# ============================================================
# PROJECT INFORMATION
# ============================================================

st.sidebar.caption(
    "Built with Python • Pandas • Scikit-learn • Streamlit"
)


# ============================================================
# PAGE ROUTING
# ============================================================

if page == "📊 Market Overview":
    show_dashboard(df)

elif page == "🎯 Find Best Jobs":
    show_job_recommendations(df)

elif page == "🧠 Skill Gap Analyzer":
    show_job_role_skill_gap(df)

elif page == "🧭 Job Role Explorer":
    show_job_role_explorer(df)