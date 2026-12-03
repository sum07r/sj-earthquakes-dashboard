# San Jose Earthquakes Dashboard (MVP)

A Football-Manager-style dashboard for the San Jose Earthquakes: squad overview, league-wide
player stats, and a scouting feature that ranks candidate players by position fit, team tactic,
and budget.

## Data sources

- **[American Soccer Analysis](https://www.americansocceranalysis.com/)** — a public, if
  undocumented, JSON API (`app.americansocceranalysis.com/api/v1/`) providing real 2026 MLS
  season stats: shooting/output (`xgoals`), ASA's position-agnostic "goals added" (g+) metric,
  passing (`xpass`), and goalkeeper-specific g+.
- **[MLSPA salary guide](https://www.mlsplayers.org/salary-guide)** — the public, current MLS
  player salary table (base salary + guaranteed compensation), scraped directly from the page.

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
(compared against MLSPA base salary), and exclude current Earthquakes players, then ranked by
that fit score.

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
