"""San Jose Earthquakes club dashboard (MVP).

Run the ETL scripts first to populate data/processed/:
    cd etl && python fetch_asa.py && python fetch_salaries.py && python build_dataset.py

Then: streamlit run app/streamlit_app.py
"""
import pandas as pd
import streamlit as st
from lib import charts, scoring
from lib.data_loader import (
    EARTHQUAKES_NAME,
    EARTHQUAKES_TEAM_ID,
    data_available,
    load_goalkeepers,
    load_meta,
    load_outfield,
)

st.set_page_config(page_title="SJ Earthquakes Dashboard", layout="wide")

st.title(f"⚽ {EARTHQUAKES_NAME} — Club Dashboard")
st.caption(
    "MVP built on American Soccer Analysis's public stats API and the MLSPA public salary "
    "guide. See **Known limitations** at the bottom of the Scouting tab before relying on this "
    "for real decisions."
)

if not data_available():
    st.error(
        "No processed data found. Run the ETL pipeline first:\n\n"
        "```\ncd etl\npython fetch_asa.py\npython fetch_salaries.py\npython build_dataset.py\n```"
    )
    st.stop()

outfield = load_outfield()
goalkeepers = load_goalkeepers()
meta = load_meta()

outfield_squad = outfield[outfield["current_team_id"] == EARTHQUAKES_TEAM_ID].copy()
gk_squad = goalkeepers[goalkeepers["current_team_id"] == EARTHQUAKES_TEAM_ID].copy()

ALL_POSITIONS = sorted(outfield["general_position"].dropna().unique().tolist()) + ["GK"]


def _combined_squad_table() -> pd.DataFrame:
    rows = []
    for _, r in outfield_squad.iterrows():
        rows.append({
            "Player": r["player_name"],
            "Position": r["general_position"],
            "Minutes": r["minutes_played"],
            "Goals": r.get("goals"),
            "xG": round(r.get("xgoals", 0) or 0, 2) if pd.notna(r.get("xgoals")) else None,
            "Top strength": scoring.top_contributing_action(r, is_gk=False),
            "Base Salary ($)": r.get("base_salary"),
        })
    for _, r in gk_squad.iterrows():
        rows.append({
            "Player": r["player_name"],
            "Position": "GK",
            "Minutes": r["minutes_played"],
            "Goals": None,
            "xG": None,
            "Top strength": scoring.top_contributing_action(r, is_gk=True),
            "Base Salary ($)": r.get("base_salary"),
        })
    return pd.DataFrame(rows)


tab1, tab2, tab3 = st.tabs(["Team Dashboard", "Player Stats", "Scouting"])

with tab1:
    st.subheader("Squad")
    squad_table = _combined_squad_table().sort_values("Minutes", ascending=False)
    st.dataframe(squad_table, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        o = outfield_squad.copy()
        o["total_g+_per96"] = o[[f"ga_{a}_per96" for a in scoring.OUTFIELD_ACTIONS]].sum(axis=1, skipna=True)
        fig = charts.squad_bar_chart(
            o, "total_g+_per96", "player_name",
            "Overall goals added per 96 min (outfield squad)", "g+ per 96",
        )
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        all_squad = squad_table.dropna(subset=["Minutes"])
        fig2 = charts.squad_bar_chart(all_squad, "Minutes", "Player", "Minutes played this season", "Minutes")
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    scope = st.radio("Scope", [f"{EARTHQUAKES_NAME} only", "Full league"], horizontal=True)
    scoped_outfield = outfield_squad if scope.startswith("San Jose") else outfield
    scoped_gk = gk_squad if scope.startswith("San Jose") else goalkeepers

    display_cols = [
        "player_name", "general_position", "team_name", "minutes_played",
        "goals", "xgoals", "primary_assists", "base_salary",
    ]
    st.subheader("Outfield players")
    st.dataframe(
        scoped_outfield[[c for c in display_cols if c in scoped_outfield.columns]]
        .rename(columns={
            "player_name": "Player", "general_position": "Position", "team_name": "Club",
            "minutes_played": "Minutes", "goals": "Goals", "xgoals": "xG",
            "primary_assists": "Assists", "base_salary": "Base Salary ($)",
        })
        .sort_values("Minutes", ascending=False),
        use_container_width=True, hide_index=True,
    )
    st.subheader("Goalkeepers")
    gk_cols = ["player_name", "team_name", "minutes_played", "base_salary"]
    st.dataframe(
        scoped_gk[[c for c in gk_cols if c in scoped_gk.columns]]
        .rename(columns={
            "player_name": "Player", "team_name": "Club",
            "minutes_played": "Minutes", "base_salary": "Base Salary ($)",
        })
        .sort_values("Minutes", ascending=False),
        use_container_width=True, hide_index=True,
    )

    st.divider()
    st.subheader("Player percentile profile")
    name_to_row = {}
    for _, r in scoped_outfield.iterrows():
        name_to_row[r["player_name"]] = ("outfield", r)
    for _, r in scoped_gk.iterrows():
        name_to_row[r["player_name"]] = ("gk", r)

    if name_to_row:
        chosen_name = st.selectbox("Select a player", sorted(name_to_row.keys()))
        kind, row = name_to_row[chosen_name]
        is_gk = kind == "gk"
        actions = scoring.GK_ACTIONS if is_gk else scoring.OUTFIELD_ACTIONS
        values = [row.get(f"pctl_{a}") for a in actions]
        if all(pd.isna(v) for v in values):
            st.info(f"{chosen_name} has under {meta.get('min_minutes_floor', 300)} minutes this season — not enough data for a percentile profile.")
        else:
            labels = [a.capitalize() for a in actions]
            fig3 = charts.percentile_profile_chart(labels, values, f"{chosen_name} — percentile vs. same-position peers")
            st.plotly_chart(fig3, use_container_width=True)

with tab3:
    st.subheader("Find a player who fits")
    c1, c2, c3 = st.columns(3)
    with c1:
        position = st.selectbox("Position needed", ALL_POSITIONS)
    with c2:
        tactic = st.selectbox("Team tactic", scoring.TACTICS)
    with c3:
        budget = st.number_input("Budget ($, base salary)", min_value=0, value=500_000, step=50_000)

    if st.button("Find candidates", type="primary"):
        is_gk = position == "GK"
        pool = goalkeepers if is_gk else outfield[outfield["general_position"] == position]
        pool = pool[pool["current_team_id"] != EARTHQUAKES_TEAM_ID].copy()

        with_salary = pool[pool["base_salary"].notna() & (pool["base_salary"] <= budget)].copy()
        unknown_salary = pool[pool["base_salary"].isna()].copy()

        with_salary["Fit Score"] = with_salary.apply(lambda r: scoring.fit_score(r, tactic, is_gk), axis=1)
        with_salary["Top strength"] = with_salary.apply(lambda r: scoring.top_contributing_action(r, is_gk), axis=1)
        ranked = with_salary.dropna(subset=["Fit Score"]).sort_values("Fit Score", ascending=False).head(20)

        if ranked.empty:
            st.warning("No candidates found within that budget and position. Try raising the budget.")
        else:
            out = ranked[["player_name", "team_name", "base_salary", "Fit Score", "Top strength"]].rename(columns={
                "player_name": "Player", "team_name": "Current Club", "base_salary": "Base Salary ($)",
            })
            out["Fit Score"] = out["Fit Score"].round(1)
            st.dataframe(out, use_container_width=True, hide_index=True)

        if not unknown_salary.empty:
            with st.expander(f"{len(unknown_salary)} more candidates with unknown salary (excluded from budget filter above)"):
                unknown_salary["Fit Score"] = unknown_salary.apply(lambda r: scoring.fit_score(r, tactic, is_gk), axis=1)
                out2 = unknown_salary.dropna(subset=["Fit Score"]).sort_values("Fit Score", ascending=False).head(10)
                st.dataframe(
                    out2[["player_name", "team_name", "Fit Score"]].rename(
                        columns={"player_name": "Player", "team_name": "Current Club"}
                    ),
                    use_container_width=True, hide_index=True,
                )

    st.caption(
        "⚠️ Budget is compared to the MLSPA's published **base salary** only — real transfers also "
        "involve transfer fees, loan terms, and MLS allocation/TAM money, none of which are modeled here."
    )

    with st.expander("Known limitations"):
        st.markdown(
            f"""
- **Data source**: season **{meta.get('season_used')}** stats from American Soccer Analysis's
  public API, which is undocumented/unofficial — confirmed working when this was built, but
  not guaranteed stable.
- **Salary matching**: player names are matched between ASA and the MLSPA salary guide by basic
  normalization, not fuzzy matching — some players will show no salary.
  Unmatched Earthquakes players: {", ".join(meta.get("unmatched_salary_names_earthquakes", [])) or "none"}.
- **Minutes floor**: players under {meta.get('min_minutes_floor', 300)} minutes this season are
  excluded from percentiles and scouting (too small a sample to be meaningful).
- **Budget vs. real cost**: base salary is a proxy for transfer cost, not a real transfer fee.
- **Mid-season transfers**: a player's club reflects only their most recent team this season.
            """
        )
