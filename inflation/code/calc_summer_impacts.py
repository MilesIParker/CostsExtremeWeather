import argparse
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("CPI0100", "CPIPROCX", "CPIUNPROC")


class PrecomputedDraws:
    def __init__(self, draws):
        self.draws = draws

    def multivariate_normal(self, mean, covariance, size, check_valid):
        if size != len(self.draws) or len(mean) != self.draws.shape[1]:
            raise ValueError("Precomputed coefficient draws do not match model dimensions")
        return self.draws


def calculate(panel, coefficients, covariance, rng, samples):
    summer = panel.loc[
        pd.to_datetime(panel["time"]).dt.year.eq(2026)
        & pd.to_datetime(panel["time"]).dt.month.isin([6, 7, 8])
    ].copy()
    summer["month"] = pd.to_datetime(summer["time"]).dt.month
    summer = summer.dropna(subset=["Tmean_d", "Tmean_m"])
    if summer.duplicated(["wbcode", "month"]).any():
        raise ValueError("Duplicate summer country/month observations")
    complete = summer.groupby("wbcode")["month"].nunique()
    summer = summer.loc[summer.wbcode.isin(complete[complete.eq(3)].index)]
    summer = summer.sort_values(["wbcode", "month"])
    countries = summer.wbcode.unique()
    if not len(countries):
        raise ValueError("No countries have complete June-August 2026 climate data")
    terms = [
        variable if lag == 0 else f"l({variable}, {lag})"
        for variable in ("Tmean_d", "Tmean_m_i_Tmean_d")
        for lag in range(12)
    ]
    if set(coefficients.index) != set(terms):
        raise ValueError("Expected the 24 temperature and interaction coefficients")
    covariance = covariance.loc[terms, terms]
    if not np.allclose(covariance, covariance.T):
        raise ValueError("Covariance matrix is not symmetric")
    draws = rng.multivariate_normal(
        coefficients.loc[terms].to_numpy(), covariance.to_numpy(), size=samples,
        check_valid="raise",
    )
    anomalies = summer.Tmean_d.to_numpy().reshape(-1, 3)
    baseline = summer.Tmean_m.to_numpy().reshape(-1, 3)
    impact = anomalies[None, :, :, None] * (
        draws[:, None, None, :12]
        + baseline[None, :, :, None] * draws[:, None, None, 12:]
    )
    cumulative = np.zeros((samples, len(countries), 14))
    for month in range(3):
        cumulative[:, :, month:month + 12] += impact[:, :, month, :]
    return countries, cumulative.cumsum(axis=-1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--samples", type=int, default=100)
    parser.add_argument("--coefficients", type=Path, default=ROOT / "results/2026_europe")
    parser.add_argument("--panel", type=Path, default=ROOT / "input/2026_cpi_climate.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results/2026_summer_impact")
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    panel = pd.read_csv(args.panel)
    if set(panel.aggregation_weight.unique()) != {"population"}:
        raise ValueError("Input must contain only population-weighted observations")
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    for category in CATEGORIES:
        prefix = f"{category}_population_Tmean_lintren_lag"
        coefficients = pd.read_csv(args.coefficients / f"{prefix}_coef_lagN11.csv", index_col=0)["x"]
        covariance = pd.read_csv(args.coefficients / f"{prefix}_cov_lagN11.csv", index_col=0)
        draw_file = output / f"{category}_coefficient_draws.csv"
        if not draw_file.is_file():
            raise FileNotFoundError(
                f"Run code/sample_coefficients.R before calculating impacts: {draw_file}"
            )
        draw_frame = pd.read_csv(draw_file)
        sample = draw_frame.loc[:, coefficients.index].to_numpy()
        if sample.shape != (args.samples, len(coefficients)):
            raise ValueError(
                f"Expected {args.samples} x {len(coefficients)} draws; found {sample.shape}"
            )
        countries, draws = calculate(
            panel, coefficients, covariance, PrecomputedDraws(sample), args.samples
        )
        stem = f"{category}_population"
        np.savez_compressed(
            output / f"{stem}_2026.npz", countries=countries.astype(str),
            draws=draws, seed=args.seed, samples=args.samples,
            months=pd.date_range("2026-06-01", periods=14, freq="MS").strftime("%Y-%m").to_numpy(dtype=str),
        )
        summary = pd.DataFrame({"wbcode": countries})
        for month in range(14):
            summary[f"Median ({month})"] = 100 * np.median(draws[:, :, month], axis=0)
            summary[f"10th ({month})"] = 100 * np.percentile(draws[:, :, month], 10, axis=0)
            summary[f"90th ({month})"] = 100 * np.percentile(draws[:, :, month], 90, axis=0)
        summary.to_csv(output / f"{stem}_summer_2026_impact.csv", index=False)
        print(f"Done {category}: {len(countries)} countries, {args.samples} draws")


if __name__ == "__main__":
    main()