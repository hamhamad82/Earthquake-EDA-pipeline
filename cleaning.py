"""Clean the raw USGS catalog and keep earthquakes only.

Run after the collection section of ``DSM1.ipynb`` (or after any raw catalog
with the same columns is written to ``data/raw_earthquake_data.csv``):

    python cleaning.py

Output: ``data/cleaned_earthquake_data.csv``
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
RAW_PATH = DATA_DIR / "raw_earthquake_data.csv"
CLEAN_PATH = DATA_DIR / "cleaned_earthquake_data.csv"

DROP_COLUMNS = [
    "type",                       # top-level GeoJSON type, always "Feature"
    "properties.tz",              # 100% missing
    "properties.url",
    "properties.detail",
    "properties.code",
    "properties.ids",
    "properties.sources",
    "properties.types",
    "properties.title",
    "properties.updated",         # second timestamp, not used
    "geometry.type",
    "properties.type",            # constant after filtering to earthquakes
]

US_STATES_AND_TERRITORIES = {
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
    "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming", "Puerto Rico", "Guam",
    "American Samoa", "Northern Mariana Islands", "U.S. Virgin Islands",
}

REGION_FIXES = {
    "CA": "California",
    "NV": "Nevada",
    "MX": "Mexico",
    "AK": "Alaska",
    "HI": "Hawaii",
    "TX": "Texas",
    "UT": "Utah",
    "OK": "Oklahoma",
    "WA": "Washington",
    "MT": "Montana",
    "NM": "New Mexico",
    "PR": "Puerto Rico",
}


def clean_earthquake_data(
    raw_path: Path | str = RAW_PATH,
    output_path: Path | str = CLEAN_PATH,
) -> pd.DataFrame:
    raw_path, output_path = Path(raw_path), Path(output_path)
    raw = pd.read_csv(raw_path)
    initial_rows = len(raw)

    # 1. Scope: earthquakes only. Blasts, explosions, ice quakes and landslides
    #    have different physical meaning and pollute depth/magnitude statistics.
    non_quakes = int((raw["properties.type"] != "earthquake").sum())
    df = raw[raw["properties.type"] == "earthquake"].copy()

    # 2. Drop administrative/redundant columns.
    df = df.drop(columns=[c for c in DROP_COLUMNS if c in df.columns])

    # 3. Readable names.
    df = df.rename(
        columns={
            "properties.mag": "mag",
            "properties.place": "place",
            "properties.felt": "felt",
            "properties.cdi": "cdi",
            "properties.mmi": "mmi",
            "properties.alert": "alert",
            "properties.status": "status",
            "properties.tsunami": "tsunami",
            "properties.sig": "sig",
            "properties.net": "network",
            "properties.nst": "nst",
            "properties.dmin": "dmin",
            "properties.rms": "rms",
            "properties.gap": "gap",
            "properties.magType": "mag_type",
        }
    )
    df["time"] = pd.to_datetime(df["properties.time"], utc=True)
    df = df.drop(columns=["properties.time"])

    # 4. One earthquake has no magnitude and cannot be analysed.
    null_mag = int(df["mag"].isna().sum())
    df = df.dropna(subset=["mag"]).reset_index(drop=True)

    # 5. Place/region.
    df["place"] = df["place"].fillna("Unknown").str.strip()
    df["region"] = (
        df["place"].str.split(",").str[-1].str.strip()
        .replace(REGION_FIXES)
        .str.replace(r"\s+region$", "", regex=True)
    )
    df["region"] = df["region"].replace("", "Unknown")
    df["is_us"] = df["region"].isin(US_STATES_AND_TERRITORIES)

    # 6. Zeros used as "not recorded".  cdi/mmi use a 1-10/1-12 scale, so 0 is
    #    not a valid intensity.  felt=0 is kept: it means zero felt reports.
    for column in ["nst", "dmin", "rms", "gap", "cdi", "mmi"]:
        df[column] = df[column].mask(df[column] == 0)

    # 7. Flags and time features.
    df["tsunami"] = df["tsunami"].astype(bool)
    df["above_sea_level"] = df["depth_km"] < 0
    df["date"] = df["time"].dt.date
    df["hour"] = df["time"].dt.hour
    df["day_of_week"] = df["time"].dt.day_name()

    # 8. USGS magnitude classes (not the shifted bins used previously).
    df["mag_class"] = pd.cut(
        df["mag"],
        [-np.inf, 3, 4, 5, 6, 7, 8, np.inf],
        right=False,
        labels=["micro", "minor", "light", "moderate", "strong", "major", "great"],
    )

    # 9. Standard depth classes.  Negative depths are kept and flagged.
    df["depth_class"] = pd.cut(
        df["depth_km"],
        [-np.inf, 0, 70, 300, np.inf],
        right=False,
        labels=[
            "above sea level",
            "shallow (0-70 km)",
            "intermediate (70-300 km)",
            "deep (300+ km)",
        ],
    )

    # 10. PAGER alert is only issued for significant events.
    df["alert"] = df["alert"].fillna("none")

    columns = [
        "id", "time", "date", "hour", "day_of_week",
        "mag", "mag_class", "mag_type",
        "depth_km", "depth_class", "above_sea_level",
        "latitude", "longitude", "region", "place", "is_us",
        "network", "status", "tsunami", "alert",
        "felt", "cdi", "mmi", "sig", "nst", "dmin", "rms", "gap",
    ]
    df = df[columns].drop_duplicates(subset=["id"]).reset_index(drop=True)

    # 11. Integrity checks.
    assert len(df) == len(raw[raw["properties.type"] == "earthquake"]) - null_mag
    assert df["id"].is_unique
    assert df["mag"].notna().all()
    assert df["time"].notna().all()
    assert df["latitude"].between(-90, 90).all()
    assert df["longitude"].between(-180, 180).all()
    assert df["mag_class"].notna().all()
    assert df["depth_class"].notna().all()
    assert df["time"].min() >= pd.Timestamp("2026-10-01", tz="UTC")
    assert df["time"].max() < pd.Timestamp("2026-12-05", tz="UTC")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    print("Cleaning complete")
    print(f"  raw rows:            {initial_rows:,}")
    print(f"  non-earthquakes:     {non_quakes:,} removed")
    print(f"  null magnitude:      {null_mag:,} removed")
    print(f"  final earthquakes:   {len(df):,}")
    print(f"  time range:          {df['time'].min()} -> {df['time'].max()}")
    print(f"  US share:            {df['is_us'].mean():.1%}")
    print(f"  reviewed share:      {(df['status'] == 'reviewed').mean():.1%}")
    print(f"  saved:               {output_path}")
    print("\nMagnitude classes:")
    print(df["mag_class"].value_counts().sort_index().to_string())
    print("\nDepth classes:")
    print(df["depth_class"].value_counts().sort_index().to_string())
    return df


if __name__ == "__main__":
    clean_earthquake_data()
