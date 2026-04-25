"""
Utility functions for transforming raw ACLED API data into analysis-ready DataFrames.
"""
from typing import Any

import pandas as pd

from logger.logger import get_logger

logger = get_logger(__name__)

FATALITIES_COL = "fatalities"
DATE_COL = "event_date"
COUNTRY_COL = "country"
EVENT_TYPE_COL = "event_type"
DISORDER_TYPE_COL = "disorder_type"
YEAR_COL = "year"


def to_dataframe(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert raw ACLED API rows to a typed DataFrame."""
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    if DATE_COL in df.columns:
        df[DATE_COL] = pd.to_datetime(df[DATE_COL], errors="coerce")
    if FATALITIES_COL in df.columns:
        df[FATALITIES_COL] = pd.to_numeric(df[FATALITIES_COL], errors="coerce").fillna(0).astype(int)
    if YEAR_COL in df.columns:
        df[YEAR_COL] = pd.to_numeric(df[YEAR_COL], errors="coerce")
    logger.debug("DataFrame created: %d rows, %d columns", len(df), len(df.columns))
    return df


def count_by(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Count events grouped by a column, sorted descending."""
    if df.empty or group_col not in df.columns:
        return pd.DataFrame(columns=[group_col, "events"])
    result = df.groupby(group_col).size().reset_index(name="events").sort_values("events", ascending=False)
    return result


def fatalities_by(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Sum fatalities grouped by a column, sorted descending."""
    if df.empty or FATALITIES_COL not in df.columns or group_col not in df.columns:
        return pd.DataFrame(columns=[group_col, FATALITIES_COL])
    result = (
        df.groupby(group_col)[FATALITIES_COL]
        .sum()
        .reset_index()
        .sort_values(FATALITIES_COL, ascending=False)
    )
    return result


def events_over_time(df: pd.DataFrame, freq: str = "ME") -> pd.DataFrame:
    """
    Aggregate event counts over time.

    Parameters
    ----------
    freq:
        Pandas offset alias, e.g. 'ME' (month end), 'YE' (year end), 'W' (week).
    """
    if df.empty or DATE_COL not in df.columns:
        return pd.DataFrame(columns=[DATE_COL, "events"])
    result = (
        df.set_index(DATE_COL)
        .resample(freq)
        .size()
        .reset_index(name="events")
    )
    return result


def summary_stats(df: pd.DataFrame) -> dict[str, Any]:
    """Return a simple summary dict for the given DataFrame."""
    if df.empty:
        return {"total_events": 0, "total_fatalities": 0, "date_range": "N/A", "countries": []}
    stats: dict[str, Any] = {"total_events": len(df)}
    if FATALITIES_COL in df.columns:
        stats["total_fatalities"] = int(df[FATALITIES_COL].sum())
    if DATE_COL in df.columns:
        stats["date_range"] = f"{df[DATE_COL].min().date()} – {df[DATE_COL].max().date()}"
    if COUNTRY_COL in df.columns:
        stats["countries"] = sorted(df[COUNTRY_COL].unique().tolist())
    return stats


def df_to_markdown(df: pd.DataFrame, max_rows: int = 20) -> str:
    """Convert a DataFrame to a Markdown table string (truncated to max_rows)."""
    if df.empty:
        return "_No data available._"
    display = df.head(max_rows)
    return display.to_markdown(index=False)
