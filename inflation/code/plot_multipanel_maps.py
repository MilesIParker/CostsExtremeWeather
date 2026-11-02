import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {
    "CPI0100": "Food and non-alcoholic beverages",
    "CPIPROCX": "Processed food excluding alcohol/tobacco",
    "CPIUNPROC": "Unprocessed food",
}


def main():
    parser = argparse.ArgumentParser(description="Optional population-weighted summer 2026 maps")
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--layer", default=None)
    parser.add_argument("--country-column", default="GID_0")
    parser.add_argument("--month", type=int, choices=range(14), default=11)
    args = parser.parse_args()
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm
    import pandas as pd

    options = {} if args.layer is None else {"layer": args.layer}
    shapes = gpd.read_file(args.geometry, **options)
    if shapes.crs is None:
        raise ValueError("Geometry must declare its coordinate reference system")
    if args.country_column not in shapes.columns:
        raise ValueError(f"Geometry needs a country identifier column: {args.country_column}")
    shapes = shapes.to_crs("EPSG:4326")
    shapes = shapes.dissolve(by=args.country_column, as_index=False)
    figure, axes = plt.subplots(1, 3, figsize=(12, 5), layout="constrained")
    norm = BoundaryNorm([0, 0.25, 0.5, 1, 2, 4], ncolors=256, extend="both")
    period_end = pd.Timestamp("2026-06-01") + pd.DateOffset(months=args.month)
    for axis, (category, label) in zip(axes, CATEGORIES.items()):
        impacts = pd.read_csv(
            ROOT / "results/2026_summer_impact" / f"{category}_population_summer_2026_impact.csv"
        )
        missing = set(impacts.wbcode) - set(shapes[args.country_column])
        if missing:
            raise ValueError(f"Geometry missing countries: {sorted(missing)}")
        mapped = shapes.loc[shapes[args.country_column].isin(impacts.wbcode)].merge(
            impacts, left_on=args.country_column, right_on="wbcode", validate="one_to_one"
        )
        mapped.plot(
            ax=axis, column=f"Median ({args.month})", cmap="Reds", norm=norm,
            edgecolor="0.4", linewidth=0.3,
        )
        axis.set(xlim=(-22, 31), ylim=(34, 72))
        axis.set_axis_off()
        axis.set_title(label.replace(" excluding ", "\nexcluding "), fontsize=10, wrap=True)
    figure.suptitle(f"June 2026 to {period_end:%B %Y}")
    colorbar = figure.colorbar(
        plt.cm.ScalarMappable(norm=norm, cmap="Reds"), ax=axes,
        orientation="horizontal", fraction=0.045, pad=0.02,
    )
    colorbar.set_label("Cumulative price change (percentage points)")
    output = ROOT / "results/2026_summer_impact" / f"MULTIPANEL_MAP_population_2026_month{args.month}.png"
    figure.savefig(output, dpi=300)
    plt.close(figure)
    print(output)


if __name__ == "__main__":
    main()