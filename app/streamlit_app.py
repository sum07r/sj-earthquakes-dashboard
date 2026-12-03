"""MLS club dashboard (MVP) — works for any of the 30 active MLS clubs.

Run the ETL scripts first to populate data/processed/:
    cd etl && python fetch_asa.py && python fetch_salaries.py && python build_dataset.py

Then: streamlit run app/streamlit_app.py
"""
import pandas as pd
import streamlit as st
from lib import charts, scoring, styles
from lib.data_loader import (
    data_available,
    load_club_summary,
    load_goalkeepers,
    load_meta,
    load_outfield,
    load_teams,
)

st.set_page_config(page_title="MLS Club Dashboard", layout="wide", page_icon="⚽")
styles.inject()

if not data_available():
    st.title("MLS Club Dashboard")
    st.error(
        "No processed data found. Run the ETL pipeline first:\n\n"
        "```\ncd etl\npython fetch_asa.py\npython fetch_salaries.py\npython build_dataset.py\n```"
    )
    st.stop()

outfield = load_outfield()
goalkeepers = load_goalkeepers()
teams = load_teams()
club_summary = load_club_summary()
meta = load_meta()

team_names = sorted(teams["team_name"].tolist())
default_index = team_names.index("San Jose Earthquakes") if "San Jose Earthquakes" in team_names else 0
selected_name = st.selectbox("Club", team_names, index=default_index)

team_row = teams[teams["team_name"] == selected_name].iloc[0]
TEAM_ID = team_row["team_id"]
TEAM_NAME = team_row["team_name"]
TEAM_COLOR = team_row["color"]
TEAM_ABBR = team_row["team_abbreviation"]
TEAM_CONFERENCE = team_row["conference"]

club_row = club_summary[club_summary["team_id"] == TEAM_ID]
club = club_row.iloc[0] if not club_row.empty else None

styles.club_header(
    TEAM_NAME, TEAM_ABBR, TEAM_COLOR,
    f"{TEAM_CONFERENCE} Conference · MLS {meta.get('season_used', '')}",
)
st.caption(
    "MVP built on American Soccer Analysis's public stats API and the MLSPA public salary "
    "guide. See **Known limitations** at the bottom of the Scouting tab before relying on this "
    "for real decisions."
)

if club is not None:
    col_kpi, col_form = st.columns([4, 1])
    with col_kpi:
        styles.kpi_row([
            ("League Position", f"#{int(club['league_rank'])}", f"of 30 clubs · {int(club['points'])} pts"),
            ("Conference Position", f"#{int(club['conference_rank'])}", f"{TEAM_CONFERENCE} · {int(club['wins'])}W-{int(club['draws'])}D-{int(club['losses'])}L"),
            ("Last Result", club["last_result_score"], f"vs {club['last_opponent']} · {club['last_result_date']}"),
            ("Manager", str(club["current_manager"]), "head coach"),
            ("Top Scorer", f"{club['top_scorer_name']}" if pd.notna(club["top_scorer_name"]) else "—",
             f"{int(club['top_scorer_goals'])} goals" if pd.notna(club["top_scorer_goals"]) else ""),
            ("Most Assists", f"{club['most_assists_name']}" if pd.notna(club["most_assists_name"]) else "—",
             f"{int(club['most_assists_count'])} assists" if pd.notna(club["most_assists_count"]) else ""),
        ])
    with col_form:
        st.markdown('<div class="kpi-label" style="margin-bottom:6px;">FORM (LAST 5)</div>', unsafe_allow_html=True)
        st.markdown(styles.form_dots_html(str(club["form"])), unsafe_allow_html=True)
    st.caption("All 2026 fixtures are complete (regular season + playoffs) — no next fixture scheduled yet.")

outfield_squad = outfield[outfield["current_team_id"] == TEAM_ID].copy()
gk_squad = goalkeepers[goalkeepers["current_team_id"] == TEAM_ID].copy()

ALL_POSITIONS = sorted(outfield["general_position"].dropna().unique().tolist()) + ["GK"]


def _combined_squad_table() -> pd.DataFrame:
    rows = []
    for _, r in outfield_squad.iterrows():
        top_action = scoring.top_contributing_action(r, is_gk=False)
        top_pctl = r.get(f"pctl_{top_action.lower()}") if top_action != "N/A" else None
        rows.append({
            "Player": r["player_name"],
            "Position": r["general_position"],
            "Minutes": r["minutes_played"],
            "Goals": r.get("goals"),
            "xG": round(r.get("xgoals", 0) or 0, 2) if pd.notna(r.get("xgoals")) else None,
            "Top strength": top_action,
            "Top Pctl": round(top_pctl, 0) if pd.notna(top_pctl) else None,
            "Balanced Fit": round(scoring.fit_score(r, "Balanced", is_gk=False), 0)
            if pd.notna(scoring.fit_score(r, "Balanced", is_gk=False)) else None,
            "Base Salary ($)": r.get("base_salary"),
        })
    for _, r in gk_squad.iterrows():
        top_action = scoring.top_contributing_action(r, is_gk=True)
        top_pctl = r.get(f"pctl_{top_action.lower()}") if top_action != "N/A" else None
        rows.append({
            "Player": r["player_name"],
            "Position": "GK",
            "Minutes": r["minutes_played"],
            "Goals": None,
            "xG": None,
            "Top strength": top_action,
            "Top Pctl": round(top_pctl, 0) if pd.notna(top_pctl) else None,
            "Balanced Fit": round(scoring.fit_score(r, "Balanced", is_gk=True), 0)
            if pd.notna(scoring.fit_score(r, "Balanced", is_gk=True)) else None,
            "Base Salary ($)": r.get("base_salary"),
        })
    return pd.DataFrame(rows)


SQUAD_COLUMN_CONFIG = {
    "Top Pctl": st.column_config.ProgressColumn(
        "Top Pctl", help="Percentile of this player's best action vs. same-position peers",
        min_value=0, max_value=100, format="%.0f",
    ),
    "Balanced Fit": st.column_config.ProgressColumn(
        "Balanced Fit", help="Fit score under a Balanced tactic (0-100)",
        min_value=0, max_value=100, format="%.0f",
    ),
    "Base Salary ($)": st.column_config.NumberColumn("Base Salary ($)", format="$%d"),
}

tab1, tab2, tab3 = st.tabs(["Team Dashboard", "Player Stats", "Scouting"])

with tab1:
    styles.section_tag("Squad Overview")
    total_minutes = int(outfield_squad["minutes_played"].sum() + gk_squad["minutes_played"].sum())
    total_xg = outfield_squad["xgoals"].sum() if "xgoals" in outfield_squad.columns else 0
    total_goals = outfield_squad["goals"].sum() if "goals" in outfield_squad.columns else 0
    squad_size = len(outfield_squad) + len(gk_squad)
    styles.kpi_row([
        ("Squad Size", str(squad_size), "outfield + goalkeepers"),
        ("Minutes Played", f"{total_minutes:,}", "season total"),
        ("Goals", f"{int(total_goals)}", f"xG: {total_xg:.1f}"),
        ("Goal Diff", f"{int(club['goal_diff']):+d}" if club is not None else "—", "regular season"),
    ])

    st.subheader("Squad")
    squad_table = _combined_squad_table().sort_values("Minutes", ascending=False)
    st.dataframe(
        squad_table, use_container_width=True, hide_index=True,
        column_config=SQUAD_COLUMN_CONFIG,
    )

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

    st.divider()
    col3, col4 = st.columns(2)
    labels = [a.capitalize() for a in scoring.OUTFIELD_ACTIONS]
    with col3:
        team_avg = [outfield_squad[f"pctl_{a}"].mean() for a in scoring.OUTFIELD_ACTIONS]
        league_avg = [outfield[f"pctl_{a}"].mean() for a in scoring.OUTFIELD_ACTIONS]
        fig3 = charts.pentagon_compare_chart(
            labels,
            [(f"{TEAM_NAME} avg", team_avg), ("League average", league_avg)],
            "Squad profile vs. league average",
        )
        st.plotly_chart(fig3, use_container_width=True)
    with col4:
        avg_raw = [outfield_squad[f"ga_{a}_per96"].mean() for a in scoring.OUTFIELD_ACTIONS]
        fig4 = charts.action_breakdown_chart(labels, avg_raw, "Average goals added per 96 min, by action")
        st.plotly_chart(fig4, use_container_width=True)

with tab2:
    styles.section_tag("Player Stats")
    scope = st.radio("Scope", [f"{TEAM_NAME} only", "Full league"], horizontal=True)
    scoped_outfield = outfield_squad if scope.startswith(TEAM_NAME) else outfield
    scoped_gk = gk_squad if scope.startswith(TEAM_NAME) else goalkeepers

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
        column_config={"Base Salary ($)": st.column_config.NumberColumn("Base Salary ($)", format="$%d")},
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
        column_config={"Base Salary ($)": st.column_config.NumberColumn("Base Salary ($)", format="$%d")},
    )

    st.divider()
    st.subheader("Player percentile profile")
    name_to_row = {}
    for _, r in scoped_outfield.iterrows():
        name_to_row[r["player_name"]] = ("outfield", r)
    for _, r in scoped_gk.iterrows():
        name_to_row[r["player_name"]] = ("gk", r)

    if name_to_row:
        compare_mode = st.toggle("Compare two players", value=False)
        col_a, col_b = st.columns(2) if compare_mode else (st.container(), None)
        with col_a:
            chosen_name = st.selectbox("Player A", sorted(name_to_row.keys()), key="player_a")
        chosen_name_b = None
        if compare_mode:
            with col_b:
                options_b = [n for n in sorted(name_to_row.keys()) if n != chosen_name]
                chosen_name_b = st.selectbox("Player B", options_b, key="player_b")

        def _profile(name: str) -> tuple[str, list[str], list[float], bool]:
            kind, row = name_to_row[name]
            is_gk = kind == "gk"
            actions = scoring.GK_ACTIONS if is_gk else scoring.OUTFIELD_ACTIONS
            labels = [a.capitalize() for a in actions]
            values = [row.get(f"pctl_{a}") for a in actions]
            return name, labels, values, is_gk

        name_a, labels_a, values_a, is_gk_a = _profile(chosen_name)
        if all(pd.isna(v) for v in values_a):
            st.info(f"{name_a} has under {meta.get('min_minutes_floor', 300)} minutes this season — not enough data for a percentile profile.")
        elif compare_mode and chosen_name_b:
            name_b, labels_b, values_b, is_gk_b = _profile(chosen_name_b)
            if is_gk_a != is_gk_b:
                st.warning("Can't compare a goalkeeper with an outfield player on the same radar — pick two of the same kind.")
            elif all(pd.isna(v) for v in values_b):
                st.info(f"{name_b} has under {meta.get('min_minutes_floor', 300)} minutes this season — not enough data for a percentile profile.")
            else:
                fig = charts.pentagon_compare_chart(labels_a, [(name_a, values_a), (name_b, values_b)], f"{name_a} vs. {name_b}")
                st.plotly_chart(fig, use_container_width=True)
        else:
            fig = charts.pentagon_chart(labels_a, values_a, f"{name_a} — percentile vs. same-position peers")
            st.plotly_chart(fig, use_container_width=True)

with tab3:
    styles.section_tag("Scouting")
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
        current_squad_pool = gk_squad if is_gk else outfield_squad[outfield_squad["general_position"] == position]
        pool = pool[pool["current_team_id"] != TEAM_ID].copy()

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

            col_t, col_s = st.columns([3, 2])
            with col_t:
                st.dataframe(
                    out, use_container_width=True, hide_index=True,
                    column_config={
                        "Fit Score": st.column_config.ProgressColumn(
                            "Fit Score", min_value=0, max_value=100, format="%.1f",
                        ),
                        "Base Salary ($)": st.column_config.NumberColumn("Base Salary ($)", format="$%d"),
                    },
                )
            with col_s:
                scatter_df = out.dropna(subset=["Base Salary ($)"])
                if not scatter_df.empty:
                    st.plotly_chart(charts.fit_vs_salary_scatter(scatter_df), use_container_width=True)

            st.divider()
            st.subheader("Top candidate vs. current squad")
            actions = scoring.GK_ACTIONS if is_gk else scoring.OUTFIELD_ACTIONS
            labels = [a.capitalize() for a in actions]
            top_row = ranked.iloc[0]
            top_values = [top_row.get(f"pctl_{a}") for a in actions]
            series = [(top_row["player_name"], top_values)]
            if not current_squad_pool.empty:
                incumbent = current_squad_pool.loc[current_squad_pool["minutes_played"].idxmax()]
                incumbent_values = [incumbent.get(f"pctl_{a}") for a in actions]
                series.append((f"{incumbent['player_name']} (current)", incumbent_values))
            fig_cmp = charts.pentagon_compare_chart(labels, series, f"{top_row['player_name']} — scouting fit")
            st.plotly_chart(fig_cmp, use_container_width=True)

        if not unknown_salary.empty:
            with st.expander(f"{len(unknown_salary)} more candidates with unknown salary (excluded from budget filter above)"):
                unknown_salary["Fit Score"] = unknown_salary.apply(lambda r: scoring.fit_score(r, tactic, is_gk), axis=1)
                out2 = unknown_salary.dropna(subset=["Fit Score"]).sort_values("Fit Score", ascending=False).head(10)
                st.dataframe(
                    out2[["player_name", "team_name", "Fit Score"]].rename(
                        columns={"player_name": "Player", "team_name": "Current Club"}
                    ),
                    use_container_width=True, hide_index=True,
                    column_config={
                        "Fit Score": st.column_config.ProgressColumn("Fit Score", min_value=0, max_value=100, format="%.1f"),
                    },
                )

    st.caption(
        "⚠️ Budget is compared to the MLSPA's published **base salary** only — real transfers also "
        "involve transfer fees, loan terms, and MLS allocation/TAM money, none of which are modeled here."
    )

    with st.expander("Known limitations"):
        squad_unmatched = pd.concat([
            outfield_squad[outfield_squad["base_salary"].isna()]["player_name"],
            gk_squad[gk_squad["base_salary"].isna()]["player_name"],
        ]).tolist()
        st.markdown(
            f"""
- **Data source**: season **{meta.get('season_used')}** stats from American Soccer Analysis's
  public API, which is undocumented/unofficial — confirmed working when this was built, but
  not guaranteed stable.
- **Salary matching**: player names are matched between ASA and the MLSPA salary guide by basic
  normalization, not fuzzy matching — some players will show no salary.
  Unmatched {TEAM_NAME} players: {", ".join(squad_unmatched) or "none"}.
- **Minutes floor**: players under {meta.get('min_minutes_floor', 300)} minutes this season are
  excluded from percentiles and scouting (too small a sample to be meaningful).
- **Budget vs. real cost**: base salary is a proxy for transfer cost, not a real transfer fee.
- **Mid-season transfers**: a player's club reflects only their most recent team this season.
- **Club overview**: league/conference position and points come from ASA's regular-season game
  results (playoffs excluded from the table, included in "Form"); crest, stadium, and club honours
  aren't available from this data source.
- **Next fixture**: not shown once a season's fixtures are all complete (e.g. post-season) — there's
  nothing scheduled yet for the next season.
            """
        )
