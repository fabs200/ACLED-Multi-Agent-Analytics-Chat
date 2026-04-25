"""
ACLED API Agent.

Translates structured query parameters (from QueryParser) into ACLED API
parameters, executes the request, and returns a raw DataFrame.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from tools.acled_client import query_acled
from tools.data_utils import to_dataframe
from logger.logger import get_logger

logger = get_logger(__name__)


def fetch_data(params: dict[str, Any]) -> pd.DataFrame:
    """
    Build ACLED API parameters from parsed query dict and fetch data.

    Parameters
    ----------
    params:
        Output from ``query_parser.parse_query``.

    Returns
    -------
    DataFrame with raw ACLED events.
    """
    api_params: dict[str, Any] = {}

    # Country filter
    country = params.get("country")
    if isinstance(country, list):
        api_params["country"] = "|".join(country)
    elif isinstance(country, str):
        api_params["country"] = country

    # Year / date range
    if "year_range" in params:
        start, end = params["year_range"]
        api_params["year"] = f"{start}|{end}"
        api_params["year_where"] = "BETWEEN"
    elif "year" in params:
        api_params["year"] = params["year"]

    if "event_date_range" in params:
        start, end = params["event_date_range"]
        api_params["event_date"] = f"{start}|{end}"
        api_params["event_date_where"] = "BETWEEN"

    # Optional filters
    if "event_type" in params:
        api_params["event_type"] = params["event_type"]
    if "disorder_type" in params:
        api_params["disorder_type"] = params["disorder_type"]

    # Fields
    if "fields" in params:
        api_params["fields"] = "|".join(params["fields"])

    logger.info("ACLEDApiAgent: querying with api_params=%s", api_params)

    if not api_params:
        logger.warning("ACLEDApiAgent: no filters provided — query may return very large dataset, capping to 1 page")
        api_params["limit"] = 500

    rows = query_acled(api_params)
    df = to_dataframe(rows)
    logger.info("ACLEDApiAgent: received %d rows", len(df))
    return df
