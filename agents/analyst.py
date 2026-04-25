"""
Analyst Agent.

Performs data analysis on the raw DataFrame returned by ACLEDApiAgent.
The analysis type is determined by ``question_type`` in the query params.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from tools.data_utils import (
    count_by,
    fatalities_by,
    events_over_time,
    summary_stats,
    COUNTRY_COL,
    EVENT_TYPE_COL,
    DISORDER_TYPE_COL,
    YEAR_COL,
)
from logger.logger import get_logger

logger = get_logger(__name__)


def analyse(df: pd.DataFrame, params: dict[str, Any]) -> dict[str, Any]:
    """
    Analyse a DataFrame according to the question_type in params.

    Parameters
    ----------
    df:
        Raw events DataFrame from ACLEDApiAgent.
    params:
        Parsed query params including ``question_type``.

    Returns
    -------
    Dict with keys:
    - ``question_type``: str
    - ``summary``: dict of scalar stats
    - ``table``: pd.DataFrame (may be empty) — main result table
    - ``table_title``: str describing the table
    """
    question_type = params.get("question_type", "summary")
    logger.info("Analyst: question_type=%s, df_shape=%s", question_type, df.shape)

    result: dict[str, Any] = {
        "question_type": question_type,
        "summary": summary_stats(df),
        "table": pd.DataFrame(),
        "table_title": "",
    }

    if df.empty:
        logger.warning("Analyst: DataFrame is empty — no data to analyse")
        return result

    # Determine grouping column based on query scope
    multi_country = isinstance(params.get("country"), list) and len(params["country"]) > 1
    group_by_country = multi_country or "country" not in params

    if question_type == "count":
        grouper = COUNTRY_COL if group_by_country else EVENT_TYPE_COL
        result["table"] = count_by(df, grouper)
        result["table_title"] = f"Event counts by {grouper.replace('_', ' ')}"

    elif question_type == "fatalities":
        grouper = COUNTRY_COL if group_by_country else EVENT_TYPE_COL
        result["table"] = fatalities_by(df, grouper)
        result["table_title"] = f"Fatalities by {grouper.replace('_', ' ')}"

    elif question_type == "timeline":
        # Use year-level grouping for multi-year queries, month for single year
        year_range = params.get("year_range")
        if year_range and (year_range[1] - year_range[0]) > 1:
            freq = "YE"
        else:
            freq = "ME"
        result["table"] = events_over_time(df, freq=freq)
        result["table_title"] = "Events over time"

    elif question_type == "breakdown":
        result["table"] = count_by(df, EVENT_TYPE_COL)
        result["table_title"] = "Event breakdown by type"

    else:  # summary
        # Provide both event type breakdown and country breakdown
        result["table"] = count_by(df, EVENT_TYPE_COL)
        result["table_title"] = "Events by type (summary)"

    logger.info(
        "Analyst: produced table '%s' with %d rows",
        result["table_title"],
        len(result["table"]),
    )
    return result
