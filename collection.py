"""Download the complete USGS earthquake catalog for the project window.

The public API caps a single response at 20,000 events.  Requesting the whole
window in one call silently drops the oldest events, so the window is split
into small chunks and every chunk is checked against the API count endpoint.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

import pandas as pd
import requests

BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
COUNT_URL = "https://earthquake.usgs.gov/fdsnws/event/1/count"
START = "2026-10-01"
END = "2026-12-05"  # USGS treats endtime as 00:00, so this includes 4 Dec.
CHUNK_DAYS = 15
LIMIT = 20_000
DATA_DIR = Path(__file__).resolve().parent / "data"
RAW_PATH = DATA_DIR / "raw_earthquake_data.csv"


def _parse(day: str) -> datetime:
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc)


def _chunks(start: str, end: str, days: int) -> Iterator[tuple[str, str]]:
    cursor, stop = _parse(start), _parse(end)
    while cursor < stop:
        nxt = min(cursor + timedelta(days=days), stop)
        yield cursor.date().isoformat(), nxt.date().isoformat()
        cursor = nxt


def _get(session: requests.Session, url: str, params: dict) -> requests.Response:
    for attempt in range(3):
        try:
            response = session.get(url, params=params, timeout=90)
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def _count(session: requests.Session, start: str, end: str, eventtype: str | None = None) -> int:
    params = {"format": "text", "starttime": start, "endtime": end}
    if eventtype:
        params["eventtype"] = eventtype
    return int(_get(session, COUNT_URL, params).text.strip())


def _fetch_range(
    session: requests.Session, start: str, end: str, depth: int = 0
) -> list[dict]:
    params = {
        "format": "geojson",
        "starttime": start,
        "endtime": end,
        "orderby": "time-asc",
        "limit": LIMIT,
    }
    features = _get(session, BASE_URL, params).json()["features"]
    if len(features) < LIMIT:
        return features
    if depth >= 6:
        raise RuntimeError(f"Chunk {start}..{end} is still capped at {LIMIT} events")
    middle = _parse(start) + (_parse(end) - _parse(start)) / 2
    split = middle.date().isoformat()
    print(f"  chunk {start}..{end} hit the cap; splitting at {split}")
    return _fetch_range(session, start, split, depth + 1) + _fetch_range(
        session, split, end, depth + 1
    )


def collect(start: str = START, end: str = END) -> pd.DataFrame:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "DSM-earthquake-project/2.0"

    features: list[dict] = []
    for chunk_start, chunk_end in _chunks(start, end, CHUNK_DAYS):
        batch = _fetch_range(session, chunk_start, chunk_end)
        features.extend(batch)
        print(f"  {chunk_start} -> {chunk_end}: {len(batch):>6,} events")
        time.sleep(1)

    df = pd.json_normalize(features)
    df = df.drop_duplicates(subset=["id"]).sort_values("properties.time").reset_index(drop=True)

    expected = _count(session, start, end)
    expected_quakes = _count(session, start, end, "earthquake")
    quakes = int((df["properties.type"] == "earthquake").sum())
    if len(df) != expected:
        raise RuntimeError(f"Fetched {len(df):,} events but the API count is {expected:,}")
    if quakes != expected_quakes:
        raise RuntimeError(
            f"Fetched {quakes:,} earthquakes but the API count is {expected_quakes:,}"
        )

    df["properties.time"] = pd.to_datetime(df["properties.time"], unit="ms", utc=True)
    df["properties.updated"] = pd.to_datetime(df["properties.updated"], unit="ms", utc=True)

    coords = pd.DataFrame(
        df["geometry.coordinates"].tolist(),
        columns=["longitude", "latitude", "depth_km"],
        index=df.index,
    )
    df[["longitude", "latitude", "depth_km"]] = coords
    df = df.drop(columns=["geometry.coordinates"])

    df.to_csv(RAW_PATH, index=False)

    print("\nCollection complete")
    print(f"  window:      {start} -> {end} (end exclusive)")
    print(f"  events:      {len(df):,}  (API count {expected:,})")
    print(f"  earthquakes: {quakes:,}  (API count {expected_quakes:,})")
    print(f"  time range:  {df['properties.time'].min()} -> {df['properties.time'].max()}")
    print(f"  saved:       {RAW_PATH}")
    return df


if __name__ == "__main__":
    collect()
