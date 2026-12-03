"""Cached readers over the processed CSVs. The Streamlit app never hits the
network directly — run etl/fetch_asa.py, etl/fetch_salaries.py, and
etl/build_dataset.py first to (re)generate these files."""
import json
import os

import pandas as pd
import streamlit as st

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "processed")

EARTHQUAKES_TEAM_ID = "0KPqjA456v"
EARTHQUAKES_NAME = "San Jose Earthquakes"


@st.cache_data
def load_teams() -> pd.DataFrame:
    return pd.read_csv(os.path.join(PROCESSED_DIR, "teams.csv"))


@st.cache_data
def load_outfield() -> pd.DataFrame:
    return pd.read_csv(os.path.join(PROCESSED_DIR, "player_full.csv"))


@st.cache_data
def load_goalkeepers() -> pd.DataFrame:
    return pd.read_csv(os.path.join(PROCESSED_DIR, "gk_full.csv"))


@st.cache_data
def load_club_summary() -> pd.DataFrame:
    return pd.read_csv(os.path.join(PROCESSED_DIR, "club_summary.csv"))


@st.cache_data
def load_meta() -> dict:
    with open(os.path.join(PROCESSED_DIR, "meta.json")) as f:
        return json.load(f)


def data_available() -> bool:
    required = ["teams.csv", "player_full.csv", "gk_full.csv", "club_summary.csv", "meta.json"]
    return all(os.path.exists(os.path.join(PROCESSED_DIR, f)) for f in required)
