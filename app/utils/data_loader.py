from pathlib import Path

import pandas as pd
import streamlit as st


# ============================================================
# PROJECT ROOT
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ============================================================
# DATA PATHS
# ============================================================

DATA_PATH = (
    BASE_DIR
    / "data"
    / "saved_objects"
    / "df_final.pkl.gz"
)

UNIQUE_ROLES_PATH = (
    BASE_DIR
    / "data"
    / "saved_objects"
    / "unique_roles.pkl"
)


# ============================================================
# LOAD MAIN DATASET
# ============================================================

@st.cache_data
def load_data():
    """
    Load the complete processed job-market dataset.

    This is used for actual analysis after a role has been selected.
    """

    return pd.read_pickle(DATA_PATH)


# ============================================================
# LOAD LIGHTWEIGHT ROLE LIST
# ============================================================

@st.cache_data
def load_unique_roles():
    """
    Load only the unique normalized job roles.

    This file is intentionally kept separate from df_final so that
    role searching does not repeatedly process the full dataset.
    """

    import pickle

    with open(UNIQUE_ROLES_PATH, "rb") as f:
        roles = pickle.load(f)

    return roles