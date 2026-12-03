"""Scrapes the public MLSPA salary guide into data/processed/salaries.csv."""
import io
import os

import pandas as pd
import requests

URL = "https://www.mlsplayers.org/salary-guide"
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")


def _clean_dollars(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.replace(r"[$,]", "", regex=True)
        .replace("nan", None)
        .astype(float)
    )


def fetch_salaries() -> pd.DataFrame:
    resp = requests.get(URL, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    tables = pd.read_html(io.StringIO(resp.text), flavor="bs4")
    df = tables[0]
    df["player_name"] = df["First Name"].str.strip() + " " + df["Last Name"].str.strip()
    df["base_salary"] = _clean_dollars(df["Base Salary"])
    df["guaranteed_comp"] = _clean_dollars(df["Guaranteed"])
    df = df.rename(columns={"Club": "club", "Position": "salary_guide_position"})
    return df[["player_name", "club", "salary_guide_position", "base_salary", "guaranteed_comp"]]


def main() -> None:
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    df = fetch_salaries()
    print(f"Fetched {len(df)} salary rows.")
    sj = df[df["club"] == "San Jose Earthquakes"]
    print(f"San Jose Earthquakes rows: {len(sj)}")
    out_path = os.path.join(PROCESSED_DIR, "salaries.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
