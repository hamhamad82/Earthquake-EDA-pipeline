# Earthquake catalog analysis — 1 Oct to 4 Dec 2026

Complete USGS earthquake catalog, cleaned to earthquakes only, plus an
exploratory analysis notebook.

## Data

| | |
|---|---|
| Source | [USGS FDSN Event API](https://earthquake.usgs.gov/fdsnws/event/1/) |
| Window | 2026-10-01 → 2026-12-05 (`endtime` is exclusive, so 4 Dec is included) |
| Raw | 23,731 events: 23,097 earthquakes + 634 blasts/explosions/ice quakes/landslides |
| Clean | **23,096 earthquakes**, 28 columns |
| Coverage | 2026-10-01 00:00 → 2026-12-04 23:58 UTC (65 days) |

## Pipeline

1. **`collection.py`** — splits the window into 15-day chunks, retries failures,
   follows the 20,000-event cap, and reconciles the result against the API
   `/count` endpoint. The old single request silently lost the oldest ~9 days.
2. **`cleaning.py`** — keeps `type == earthquake`, drops administrative columns,
   parses UTC, normalises regions, handles sentinel zeros, adds USGS magnitude
   classes and depth classes, and writes `data/cleaned_earthquake_data.csv`.
3. **`DSM1.ipynb`** — inspection, cleaning reconciliation, eight-question EDA,
   key findings, and limitations.

## Key findings

- **23,096 earthquakes** in 65 days (355/day); median **M1.7**.
- **83%** are below M3; only **3** reach M7+ (largest: **M7.7 Panama**, 9 Oct).
- **88%** are shallower than 70 km; **0.9%** are deeper than 300 km.
- **88%** are located in the US; **Alaska alone supplies 35%** — the catalog
  reflects detection coverage, not true global seismicity.
- The US catalog is complete near **M1.9** (`b ≈ 0.68`); the global catalog near
  **M4.5** (`b ≈ 1.15`). Mixing them gives a misleading b-value.
- `felt`/`cdi`/`mmi` cover only **4.6%/4.2%/2.6%** of events — felt events only.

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
felt/intensity fields, a 65-day window, aftershock clustering, and UTC-only dates.

## Reproduce

```bash
uv venv .venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python collection.py   # 5 API requests, full window
.venv/bin/python cleaning.py
.venv/bin/python -m ipykernel install --user --name dsm-earthquake \
  --display-name "DSM Earthquake (Python 3.12)"
jupyter lab                       # select the DSM Earthquake kernel
```

## Files

```
collection.py                 # chunked, reconciled download
cleaning.py                   # earthquake-only cleaning
DSM1.ipynb                    # analysis notebook
data/raw_earthquake_data.csv  # all events (audit trail)
data/cleaned_earthquake_data.csv
requirements.txt
archive/                      # previous notebook and stale script
```
