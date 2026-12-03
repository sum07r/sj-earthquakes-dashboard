# MLS Club Dashboard (MVP)

A Football-Manager-style dashboard for **any of the 30 active MLS clubs** (pick one from the
dropdown): a club overview header (league/conference position, last result, form, manager, top
scorer, most assists), a squad dashboard with FIFA-style percentile radars, league-wide player
stats, and a scouting feature that ranks candidate players by position fit, team tactic, and
budget.

## Data sources

- **[American Soccer Analysis](https://www.americansocceranalysis.com/)** — a public, if
  undocumented, JSON API (`app.americansocceranalysis.com/api/v1/`) providing real 2026 MLS
  season stats: shooting/output (`xgoals`), ASA's position-agnostic "goals added" (g+) metric,
  passing (`xpass`), goalkeeper-specific g+, the full match schedule/results (`games`), and a
  manager lookup (`managers`). Club standings, form, last result, and top scorer/assists are all
  derived from this raw match and player data — ASA doesn't publish a standings endpoint directly.
- **[MLSPA salary guide](https://www.mlsplayers.org/salary-guide)** — the public, current MLS
  player salary table (base salary + guaranteed compensation), scraped directly from the page.
- **Conference assignment and club accent colors** are hardcoded in `etl/mls_team_meta.py` (not
  available from ASA) — also used to filter ASA's team list down to the 30 currently-active clubs.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cd etl
python fetch_asa.py        # pulls raw ASA data -> data/raw/
python fetch_salaries.py   # scrapes MLSPA salary guide -> data/processed/salaries.csv
python build_dataset.py    # joins everything, computes percentiles -> data/processed/

cd ..
streamlit run app/streamlit_app.py
```

Re-run the three ETL scripts any time you want fresher data — the app itself never hits the
network, it only reads the CSVs in `data/processed/`.

## How the rating/scouting engine works

Raw stats aren't comparable to each other (a goal and a completed pass aren't on the same
scale), so every player's six "goals added" action types (Dribbling, Fouling, Interrupting,
Passing, Receiving, Shooting — or the goalkeeper equivalents) are converted to a **percentile
rank against every other player at the same position, league-wide**, not summed directly. A
"team tactic" (Possession / Counter-attack / Balanced) picks how those six percentiles are
weighted into one fit score — e.g. Possession weights Passing and Receiving higher, Counter-attack
weights Dribbling and Shooting higher. Scouting candidates are filtered by position, budget
(compared against MLSPA base salary), and exclude players already on the selected club, then
ranked by that fit score.

## Known limitations

- The ASA API is undocumented/unofficial — confirmed working when this was built, but not an
  official, stable integration.
- Salary matching between ASA and the MLSPA guide is basic name normalization, not fuzzy
  matching — a handful of players will show no salary.
- Budget is compared to **base salary** only; real transfers involve transfer fees, loan terms,
  and MLS allocation/TAM money, none of which are modeled.
- Players under 300 minutes this season are excluded from percentiles and scouting (too small a
  sample to be meaningful).
- A player's club reflects only their most recent team this season (mid-season transfers aren't
  split out).
- League/conference position and points are computed from ASA's regular-season match results
  (playoffs are excluded from the table but included in the "Form" indicator).
- No crest, stadium, founding year, or club honours — ASA doesn't publish them, so the club
  header uses a colored badge instead of a real logo.
- "Next fixture" only shows once a new season's schedule exists; once a season's matches are all
  complete, the header shows the last result and standings only.
