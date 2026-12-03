"""Fit-score formula: a weighted average of a player's position-relative
percentiles. Never sums raw stats directly (they're on incomparable scales)."""
import pandas as pd

OUTFIELD_ACTIONS = ["dribbling", "fouling", "interrupting", "passing", "receiving", "shooting"]
GK_ACTIONS = ["claiming", "fielding", "handling", "passing", "shotstopping", "sweeping"]

TACTICS = ["Possession", "Counter-attack", "Balanced"]

TACTIC_WEIGHTS: dict[str, dict[str, float]] = {
    "Possession": {
        "passing": 2, "receiving": 2, "dribbling": 1,
        "shooting": 1, "interrupting": 1, "fouling": 0.5,
    },
    "Counter-attack": {
        "dribbling": 2, "shooting": 2, "passing": 1,
        "receiving": 1, "interrupting": 1, "fouling": 0.5,
    },
    "Balanced": {
        "passing": 1, "receiving": 1, "dribbling": 1,
        "shooting": 1, "interrupting": 1, "fouling": 1,
    },
}

GK_TACTIC_WEIGHTS: dict[str, dict[str, float]] = {
    "Possession": {
        "passing": 2, "sweeping": 1.5, "shotstopping": 1,
        "claiming": 1, "handling": 1, "fielding": 0.5,
    },
    "Counter-attack": {
        "shotstopping": 2, "claiming": 1.5, "handling": 1,
        "fielding": 1, "passing": 0.5, "sweeping": 0.5,
    },
    "Balanced": {action: 1 for action in GK_ACTIONS},
}


def fit_score(row: pd.Series, tactic: str, is_gk: bool) -> float:
    weights = (GK_TACTIC_WEIGHTS if is_gk else TACTIC_WEIGHTS)[tactic]
    total_weight = sum(weights.values())
    weighted_sum = 0.0
    for action, weight in weights.items():
        pctl = row.get(f"pctl_{action}")
        if pd.isna(pctl):
            total_weight -= weight
            continue
        weighted_sum += pctl * weight
    if total_weight <= 0:
        return float("nan")
    return weighted_sum / total_weight


def top_contributing_action(row: pd.Series, is_gk: bool) -> str:
    actions = GK_ACTIONS if is_gk else OUTFIELD_ACTIONS
    best_action, best_value = None, float("-inf")
    for action in actions:
        val = row.get(f"pctl_{action}")
        if pd.notna(val) and val > best_value:
            best_action, best_value = action, val
    return best_action.capitalize() if best_action else "N/A"
