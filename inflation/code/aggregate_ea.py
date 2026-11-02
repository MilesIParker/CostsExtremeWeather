from pathlib import Path
import argparse

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("CPI0100", "CPIPROCX", "CPIUNPROC")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results/2026_summer_impact")
    args = parser.parse_args()
    weights = pd.read_excel(ROOT / "input/country_weights.xlsx", sheet_name="country_weights_EA")
    weights.columns = weights.columns.map(str)
    weights = weights.loc[weights.geo.ne("EL") & weights.wbcode.notna()]
    weights = weights.drop_duplicates("wbcode").set_index("wbcode")["2026"]
    output = args.results
    rows = []
    for category in CATEGORIES:
        country = pd.read_csv(
            output / f"{category}_population_summer_2026_impact.csv"
        ).set_index("wbcode")
        missing = weights[weights.gt(0)].index.difference(country.index)
        if len(missing):
            raise ValueError(f"Missing euro-area countries for {category}: {missing.tolist()}")
        for month in range(14):
            rows.append({
                "month": month,
                "year": 2026,
                "coicop": category,
                "agg_weight": "population",
                "ea_median": (country[f"Median ({month})"] * weights).sum(),
                "ea_10": (country[f"10th ({month})"] * weights).sum(),
                "ea_90": (country[f"90th ({month})"] * weights).sum(),
            })
    pd.DataFrame(rows).to_csv(output / "ea_aggregates.csv", index=False)


if __name__ == "__main__":
    main()
