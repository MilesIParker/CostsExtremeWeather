import argparse
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Replicate population-weighted summer 2026 food impacts")
    parser.add_argument("--reference", action="store_true", help="Use checked-in UK-inclusive August 2026 coefficients")
    parser.add_argument("--rscript", default="Rscript", help="Rscript executable or full path")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--samples", type=int, default=10000)
    parser.add_argument("--maps", action="store_true")
    parser.add_argument("--geometry", type=Path)
    parser.add_argument("--layer")
    parser.add_argument("--country-column", default="GID_0")
    parser.add_argument("--month", type=int, choices=range(14), default=11)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    if args.maps and (args.geometry is None or not args.geometry.is_file()):
        parser.error("--maps requires --geometry pointing to an existing boundary file")
    coefficients = ROOT / "results/2026_europe"
    executable = shutil.which(args.rscript)
    if executable is None and Path(args.rscript).is_file():
        executable = str(Path(args.rscript).resolve())
    if executable is None:
        parser.error("Rscript not found; supply --rscript")
    if not args.reference:
        subprocess.run([executable, str(ROOT / "code/regressions.R")], check=True)
    output = ROOT / "results/2026_summer_impact"
    subprocess.run([
        executable, str(ROOT / "code/sample_coefficients.R"), str(coefficients),
        str(output), str(args.samples), str(args.seed),
    ], check=True)
    subprocess.run([
        sys.executable, str(ROOT / "code/calc_summer_impacts.py"),
        "--coefficients", str(coefficients), "--seed", str(args.seed),
        "--samples", str(args.samples),
    ], check=True)
    subprocess.run([sys.executable, str(ROOT / "code/aggregate_ea.py")], check=True)
    for category in ("CPI0100", "CPIPROCX", "CPIUNPROC"):
        (output / f"{category}_coefficient_draws.csv").unlink(missing_ok=True)
    (output / "R_sampling_session_info.txt").unlink(missing_ok=True)
    if args.maps:
        command = [
            sys.executable, str(ROOT / "code/plot_multipanel_maps.py"),
            "--geometry", str(args.geometry.resolve()), "--month", str(args.month),
            "--country-column", args.country_column,
        ]
        if args.layer is not None:
            command.extend(["--layer", args.layer])
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()