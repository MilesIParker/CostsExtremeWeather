# Summer 2026 Food Price Impacts

This package estimates and applies impacts of temperature shocks on food prices, with the application to summer 2026. Its frozen panel includes Eurostat HICP through August 2026 and UK CPI through August 2026. It starts from the prepared panel; online retrieval and data merging are outside the replication workflow. No file outside this directory is needed for estimation or impact calculations.

## Input data (provided with the package)

# Consumer food prices
- Food and non-alcoholic beverages: CPI0100
- Processed food excluding alcohol and tobacco: CPIPROCX.
- Unprocessed food: CPIUNPROC
- HICP for 35 countries; sources: Eurostat for 34 countries plus the ONS for UK.
- Temperature anomalies derived from ERA5, aggregated across countries based on population weights. 

## Scope
- Data and codes to estimate the response of consumer food prices to temperature anomalies, depending on the country's historical baseline temperature in the specific month. 
- Subsequently, estimated coefficients are used to calculate the impact of June-August 2026 temperature shocks, propagated through lags 0-11.
- Codes also include euro-area aggregation.

## Setup And Run

Use Python 3.10+ and R with `fixest`, `readr`, `MASS`, and `dplyr` installed. From this directory:

```sh
python -m pip install -r requirements.txt
Rscript -e 'install.packages(c("fixest", "readr", "MASS", "dplyr"), repos="https://cloud.r-project.org")'
python run_replication.py
```


To skip regression estimation and use the checked-in UK-inclusive coefficients:

```sh
python run_replication.py --reference
```

Defaults are `--seed 2026 --samples 10000`, matching the checked-in results. Both modes write to the same results directory and replace previous generated outputs. 

## Optional Maps

Map boundary data are not included. Supply a licensed, country-level boundary file with an assigned CRS and an ISO3 identifier column (default `GID_0`, as in the original GADM input). All 35 impact countries must be represented. Multiple features per country are dissolved; data are converted to EPSG:4326. Files requiring a layer can use `--layer NAME`.

```sh
python -m pip install -r requirements-maps.txt
python run_replication.py --reference --maps --geometry /path/to/countries.gpkg --layer NAME
```

Use `--country-column ISO3` for another identifier column. Geometry paths are interpreted relative to the caller's working directory. Maps use median impacts and the original European view and red color breaks, with negative and above-range values indicated by colorbar extensions. The default `--month 11` is June 2026-May 2027. Offset 0 is June 2026; offset 13 is July 2027.

## Files And Outputs

- `input/2026_cpi_climate.csv`: reduced prepared panel (11,200 rows, 13 columns), through August 2026, population weighting.
- `input/country_weights.xlsx`: 2026 euro-area weights used for reported aggregation.
- `code/regressions.R`: original fixed-effects specification. Writes six CSVs, model summaries, and R session information to `results/2026_europe/`.
- `code/sample_coefficients.R`: produces seeded multivariate-normal coefficient draws using MASS.
- `code/calc_summer_impacts.py`: applies those draws and writes three summary CSVs and three compressed simulation archives to `results/2026_summer_impact/`.
- `code/aggregate_ea.py`: produces weighted euro-area summaries using the included 2026 weights.
- `code/plot_multipanel_maps.py`: optional three-panel PNG in the same 2026 impact directory.

Each simulation archive contains `draws` (sample x country x 14 months), `countries`, calendar `months`, `seed`, and `samples`. Draws are unscaled log-price effects; summary CSVs multiply by 100, preserving the original percentage-point convention. The 10th/90th percentiles describe coefficient-draw uncertainty only.

## Method And Reproducibility

Estimation preserves `dlCPI ~ l(Tmean_d,0:11) + l(Tmean_m_i_Tmean_d,0:11) | wbcode[year] + date + wbcodemon`, with country/date panel identifiers. The original default `fixest` covariance behavior is retained. Missing observations are handled by `fixest`. Each country's impact requires all three summer climate observations.