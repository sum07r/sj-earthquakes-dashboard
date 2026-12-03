"""Joins the raw ASA JSON + scraped salaries into the processed CSVs the
Streamlit app reads. Run after fetch_asa.py and fetch_salaries.py.

Writes:
  data/processed/teams.csv
  data/processed/player_full.csv   (outfield players)
  data/processed/gk_full.csv       (goalkeepers)
  data/processed/meta.json         (season used, unmatched salary names)
"""
import json
import os
from typing import Any

import numpy as np
import pandas as pd

from name_match import normalize_name

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")

EARTHQUAKES_TEAM_ID = "0KPqjA456v"
MIN_MINUTES = 300

OUTFIELD_ACTIONS = ["Dribbling", "Fouling", "Interrupting", "Passing", "Receiving", "Shooting"]
GK_ACTIONS = ["Claiming", "Fielding", "Handling", "Passing", "Shotstopping", "Sweeping"]


def _load_raw(name: str) -> list[dict[str, Any]]:
    with open(os.path.join(RAW_DIR, f"{name}.json")) as f:
        return json.load(f)


def _current_team_id(team_id: Any) -> str | None:
    """ASA uses a JSON array for team_id on mid-season-transfer players; the
    last entry is their most recent club."""
    if isinstance(team_id, list):
        return team_id[-1] if team_id else None
    return team_id


def _pivot_goals_added(rows: list[dict[str, Any]], actions: list[str]) -> pd.DataFrame:
    base_cols = ["player_id", "team_id", "minutes_played"]
    has_general_position = "general_position" in rows[0] if rows else False
    if has_general_position:
        base_cols.append("general_position")

    records = []
    for row in rows:
        rec = {col: row.get(col) for col in base_cols}
        by_action = {d["action_type"]: d["goals_added_raw"] for d in row["data"]}
        for action in actions:
            rec[f"ga_{action.lower()}_raw"] = by_action.get(action, np.nan)
        records.append(rec)
    return pd.DataFrame.from_records(records)


def _add_per96_and_percentiles(df: pd.DataFrame, actions: list[str]) -> pd.DataFrame:
    df = df.copy()
    safe_minutes = df["minutes_played"].replace(0, np.nan)
    for action in actions:
        raw_col = f"ga_{action.lower()}_raw"
        per96_col = f"ga_{action.lower()}_per96"
        df[per96_col] = df[raw_col] * 96 / safe_minutes

    eligible = df[df["minutes_played"] >= MIN_MINUTES].copy()
    pctl_cols = []
    group_col = "general_position" if "general_position" in df.columns else None
    for action in actions:
        per96_col = f"ga_{action.lower()}_per96"
        pctl_col = f"pctl_{action.lower()}"
        pctl_cols.append(pctl_col)
        if group_col:
            eligible[pctl_col] = eligible.groupby(group_col)[per96_col].rank(pct=True) * 100
        else:
            eligible[pctl_col] = eligible[per96_col].rank(pct=True) * 100

    df = df.merge(eligible[["player_id"] + pctl_cols], on="player_id", how="left")
    return df


def build_outfield() -> tuple[pd.DataFrame, list[str]]:
    xgoals = pd.DataFrame(_load_raw("xgoals"))
    goals_added = _pivot_goals_added(_load_raw("goals_added"), OUTFIELD_ACTIONS)
    xpass = pd.DataFrame(_load_raw("xpass"))
    players = pd.DataFrame(_load_raw("players")).drop_duplicates(subset="player_id", keep="first")
    teams = pd.DataFrame(_load_raw("teams"))
    salaries = pd.read_csv(os.path.join(PROCESSED_DIR, "salaries.csv"))

    df = xgoals.merge(
        goals_added.drop(columns=["team_id", "minutes_played", "general_position"], errors="ignore"),
        on="player_id",
        how="left",
    )
    df = df.merge(
        xpass.drop(columns=["team_id", "minutes_played", "general_position"], errors="ignore"),
        on="player_id",
        how="left",
    )
    df = df.merge(players[["player_id", "player_name", "nationality"]], on="player_id", how="left")

    df["current_team_id"] = df["team_id"].apply(_current_team_id)
    df = df.merge(
        teams[["team_id", "team_name", "team_abbreviation"]],
        left_on="current_team_id",
        right_on="team_id",
        how="left",
        suffixes=("", "_team"),
    )

    df = _add_per96_and_percentiles(df, OUTFIELD_ACTIONS)

    df["name_key"] = df["player_name"].apply(normalize_name)
    salaries["name_key"] = salaries["player_name"].apply(normalize_name)
    df = df.merge(
        salaries[["name_key", "base_salary", "guaranteed_comp", "club"]],
        on="name_key",
        how="left",
        suffixes=("", "_salary"),
    )

    # Goalkeepers also show up in the outfield xgoals/goals-added endpoints (with
    # ~0 shooting output and no outfield goals-added data) — their real, complete
    # stats live in gk_full.csv, so drop these incomplete duplicate rows here.
    df = df[df["general_position"] != "GK"].reset_index(drop=True)

    squad = df[df["current_team_id"] == EARTHQUAKES_TEAM_ID]
    unmatched = squad[squad["base_salary"].isna()]["player_name"].tolist()
    return df, unmatched


def build_goalkeepers() -> tuple[pd.DataFrame, list[str]]:
    gk = _pivot_goals_added(_load_raw("gk_goals_added"), GK_ACTIONS)
    gk["general_position"] = "GK"
    players = pd.DataFrame(_load_raw("players")).drop_duplicates(subset="player_id", keep="first")
    teams = pd.DataFrame(_load_raw("teams"))
    salaries = pd.read_csv(os.path.join(PROCESSED_DIR, "salaries.csv"))

    gk = gk.merge(players[["player_id", "player_name", "nationality"]], on="player_id", how="left")
    gk["current_team_id"] = gk["team_id"].apply(_current_team_id)
    gk = gk.merge(
        teams[["team_id", "team_name", "team_abbreviation"]],
        left_on="current_team_id",
        right_on="team_id",
        how="left",
        suffixes=("", "_team"),
    )

    gk = _add_per96_and_percentiles(gk, GK_ACTIONS)

    gk["name_key"] = gk["player_name"].apply(normalize_name)
    salaries["name_key"] = salaries["player_name"].apply(normalize_name)
    gk = gk.merge(
        salaries[["name_key", "base_salary", "guaranteed_comp", "club"]],
        on="name_key",
        how="left",
        suffixes=("", "_salary"),
    )

    squad = gk[gk["current_team_id"] == EARTHQUAKES_TEAM_ID]
    unmatched = squad[squad["base_salary"].isna()]["player_name"].tolist()
    return gk, unmatched


def main() -> None:
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    teams = pd.DataFrame(_load_raw("teams"))
    teams.to_csv(os.path.join(PROCESSED_DIR, "teams.csv"), index=False)

    outfield, unmatched_outfield = build_outfield()
    outfield.to_csv(os.path.join(PROCESSED_DIR, "player_full.csv"), index=False)
    print(f"Wrote player_full.csv: {len(outfield)} rows")

    gk, unmatched_gk = build_goalkeepers()
    gk.to_csv(os.path.join(PROCESSED_DIR, "gk_full.csv"), index=False)
    print(f"Wrote gk_full.csv: {len(gk)} rows")

    with open(os.path.join(RAW_DIR, "meta.json")) as f:
        meta = json.load(f)
    meta["min_minutes_floor"] = MIN_MINUTES
    meta["unmatched_salary_names_earthquakes"] = unmatched_outfield + unmatched_gk
    with open(os.path.join(PROCESSED_DIR, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)

    squad = outfield[outfield["current_team_id"] == EARTHQUAKES_TEAM_ID]
    gk_squad = gk[gk["current_team_id"] == EARTHQUAKES_TEAM_ID]
    print(f"\nEarthquakes squad: {len(squad)} outfield + {len(gk_squad)} GK = {len(squad) + len(gk_squad)} total")
    print(f"Unmatched salary names (Earthquakes): {unmatched_outfield + unmatched_gk}")
    no_pctl = squad[squad["pctl_passing"].isna()]["player_name"].tolist()
    print(f"Earthquakes outfield players below {MIN_MINUTES}-minute floor (no percentiles): {no_pctl}")


if __name__ == "__main__":
    main()
