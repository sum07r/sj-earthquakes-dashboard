"""Fetches raw data from the (undocumented) American Soccer Analysis API and
writes it to data/raw/ as JSON. No joining/derivation happens here."""
import json
import os
import sys
from typing import Any

import requests

BASE = "https://app.americansocceranalysis.com/api/v1"
RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
SEASON_FALLBACK = ["2026", "2025", "2024"]

EARTHQUAKES_TEAM_ID = "0KPqjA456v"


def _get(path: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
    resp = requests.get(f"{BASE}{path}", params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()


def _get_with_season_fallback(path: str) -> tuple[list[dict[str, Any]], str]:
    for season in SEASON_FALLBACK:
        try:
            data = _get(path, params={"season_name": season})
        except requests.RequestException as e:
            print(f"  {path} season={season} failed: {e}", flush=True)
            continue
        if data:
            print(f"  {path} season={season}: {len(data)} rows", flush=True)
            return data, season
    raise RuntimeError(f"No data for {path} in any of {SEASON_FALLBACK}")


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)

    print("Fetching teams...", flush=True)
    teams = _get("/mls/teams")
    print(f"  {len(teams)} teams")
    with open(os.path.join(RAW_DIR, "teams.json"), "w") as f:
        json.dump(teams, f)

    print("Fetching players bio lookup...", flush=True)
    players = _get("/mls/players")
    print(f"  {len(players)} players")
    with open(os.path.join(RAW_DIR, "players.json"), "w") as f:
        json.dump(players, f)

    print("Fetching managers...", flush=True)
    managers = _get("/mls/managers")
    print(f"  {len(managers)} managers")
    with open(os.path.join(RAW_DIR, "managers.json"), "w") as f:
        json.dump(managers, f)

    season_used = None
    for name, path in [
        ("xgoals", "/mls/players/xgoals"),
        ("goals_added", "/mls/players/goals-added"),
        ("xpass", "/mls/players/xpass"),
        ("gk_goals_added", "/mls/goalkeepers/goals-added"),
        ("games", "/mls/games"),
    ]:
        print(f"Fetching {name}...", flush=True)
        data, season = _get_with_season_fallback(path)
        season_used = season_used or season
        with open(os.path.join(RAW_DIR, f"{name}.json"), "w") as f:
            json.dump(data, f)

    with open(os.path.join(RAW_DIR, "meta.json"), "w") as f:
        json.dump({"season_used": season_used}, f)

    print(f"\nDone. season_used={season_used}. Raw files in {RAW_DIR}")

    # quick sanity check: can we already see the Earthquakes squad?
    with open(os.path.join(RAW_DIR, "xgoals.json")) as f:
        xg = json.load(f)
    squad = [r for r in xg if _player_is_team(r, EARTHQUAKES_TEAM_ID)]
    print(f"Sanity check: {len(squad)} Earthquakes outfield players found in xgoals.")
    if not squad:
        print("WARNING: no Earthquakes players found — check EARTHQUAKES_TEAM_ID / team_id shape.", file=sys.stderr)


def _player_is_team(row: dict[str, Any], team_id: str) -> bool:
    tid = row.get("team_id")
    if isinstance(tid, list):
        return team_id in tid
    return tid == team_id


if __name__ == "__main__":
    main()
