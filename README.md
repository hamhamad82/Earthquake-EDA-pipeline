# Earthquake catalog analysis — October to December 2026

USGS earthquake catalog, cleaned to earthquakes only, plus an exploratory analysis
notebook.

## Data

| | |
|---|---|
| Source | [USGS FDSN Event API](https://earthquake.usgs.gov/fdsnws/event/1/) |
| Requested window | 2026-10-01 → 2026-12-05 (`endtime` is exclusive, so 4 Dec is included) |
| Raw | 20,000 events (the API maximum): 19,463 earthquakes + 537 blasts/explosions/ice quakes/landslides |
| Clean | **19,462 earthquakes**, 28 columns |
| Actual coverage | 2026-10-10 22:54 → 2026-12-04 23:58 UTC (56 days, first day partial) |

The API caps a single response at 20,000 events and returns the newest events first.
The cap is accepted: coverage starts on 10 Oct rather than 1 Oct, and the notebook
states this instead of pretending to have the full window.

## Pipeline

1. **`DSM1.ipynb`, section 1** — one USGS request with `limit=20000`. It converts
   millisecond timestamps, expands coordinates, and writes
   `data/raw_earthquake_data.csv`. No separate collection script is needed.
2. **`cleaning.py`** — keeps `type == earthquake`, drops administrative columns,
   parses UTC, normalises regions, handles sentinel zeros, adds USGS magnitude
   classes and depth classes, and writes `data/cleaned_earthquake_data.csv`.
3. **`DSM1.ipynb`** — inspection, cleaning reconciliation, eight-question EDA,
   key findings, and limitations.

## Key findings

- **19,462 earthquakes** over 56 days (354/day on full days); median **M1.7**.
- **83%** are below M3; only **2** reach M7+ (largest: **M7.4 Attu, Alaska**, 30 Nov).
- **88%** are shallower than 70 km; **1.0%** are deeper than 300 km.
- **88%** are located in the US; **Alaska alone supplies 35%**, and Alaska +
  California supply **63%** — the catalog reflects detection coverage, not true
  global seismicity.
- The US catalog is complete near **M1.9** (`b ≈ 0.67`); the global catalog near
  **M4.5** (`b ≈ 1.10`). Mixing them gives a misleading b-value.
- `felt`/`cdi`/`mmi` cover only **4.7%/4.4%/2.8%** of events — felt events only.

## Data dictionary

| Column | Meaning |
|---|---|
| `id`, `time`, `date`, `hour`, `day_of_week` | Event ID and UTC time fields |
| `mag`, `mag_class`, `mag_type` | Magnitude, USGS class, measurement type |
| `depth_km`, `depth_class`, `above_sea_level` | Depth, class, negative-depth flag |
| `latitude`, `longitude` | Epicentre |
| `region`, `place`, `is_us` | Parsed region, original place string, US flag |
| `network`, `status`, `tsunami`, `alert` | Reporting network, review status, tsunami-region flag, PAGER alert |
| `felt`, `cdi`, `mmi`, `sig` | Felt reports, intensities, significance (derived) |
| `nst`, `dmin`, `rms`, `gap` | Station count, nearest-station distance, residual, azimuthal gap |

`sig` is derived from magnitude/depth/felt; `tsunami` marks a tsunami-capable
region, not an observed wave.

## Limitations

Coverage bias from US regional networks, mixed magnitude types, sparse
felt/intensity fields, the 20,000-event cap (the first ~9 days, 1–10 Oct, are
excluded), aftershock clustering, and UTC-only dates.

## Reproduce

```bash
uv venv .venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name dsm-earthquake \
  --display-name "DSM Earthquake (Python 3.12)"
jupyter lab                       # select the DSM Earthquake kernel
```

Run the notebook top-to-bottom from the project root. Section 1 downloads the
catalog if `data/raw_earthquake_data.csv` is absent, then cleaning and the whole
analysis run in order.

## Files

```
cleaning.py                   # earthquake-only cleaning
DSM1.ipynb                    # collection, analysis notebook
data/raw_earthquake_data.csv  # 20,000 raw events (audit trail)
data/cleaned_earthquake_data.csv
requirements.txt
archive/                      # previous notebook and stale script
```
