"""
Unit tests for tools/data_utils.py
Tests DataFrame transformation and aggregation helpers.
"""
import pytest
import pandas as pd

from tools.data_utils import (
    to_dataframe,
    count_by,
    fatalities_by,
    events_over_time,
    summary_stats,
    df_to_markdown,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_ROWS = [
    {"event_date": "2023-01-15", "country": "Ukraine", "event_type": "Battles", "fatalities": "12", "year": "2023"},
    {"event_date": "2023-02-20", "country": "Ukraine", "event_type": "Protests", "fatalities": "0", "year": "2023"},
    {"event_date": "2023-03-05", "country": "Nigeria", "event_type": "Battles", "fatalities": "5", "year": "2023"},
    {"event_date": "2023-04-10", "country": "Nigeria", "event_type": "Battles", "fatalities": "3", "year": "2023"},
]


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return to_dataframe(SAMPLE_ROWS)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestToDataframe:
    def test_returns_dataframe(self):
        df = to_dataframe(SAMPLE_ROWS)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 4

    def test_empty_input_returns_empty_df(self):
        df = to_dataframe([])
        assert df.empty

    def test_fatalities_are_integers(self, sample_df):
        assert sample_df["fatalities"].dtype == int

    def test_event_date_is_datetime(self, sample_df):
        assert pd.api.types.is_datetime64_any_dtype(sample_df["event_date"])


class TestCountBy:
    def test_count_by_country(self, sample_df):
        result = count_by(sample_df, "country")
        assert "country" in result.columns
        assert "events" in result.columns
        assert result.loc[result["country"] == "Nigeria", "events"].values[0] == 2

    def test_count_by_empty_df(self):
        result = count_by(pd.DataFrame(), "country")
        assert result.empty


class TestFatalitiesBy:
    def test_fatalities_by_country(self, sample_df):
        result = fatalities_by(sample_df, "country")
        ukraine_row = result.loc[result["country"] == "Ukraine"]
        assert int(ukraine_row["fatalities"].values[0]) == 12

    def test_fatalities_missing_column(self, sample_df):
        df_no_fat = sample_df.drop(columns=["fatalities"])
        result = fatalities_by(df_no_fat, "country")
        assert result.empty


class TestEventsOverTime:
    def test_returns_dataframe(self, sample_df):
        result = events_over_time(sample_df, freq="ME")
        assert isinstance(result, pd.DataFrame)
        assert "events" in result.columns

    def test_empty_df(self):
        result = events_over_time(pd.DataFrame())
        assert result.empty


class TestSummaryStats:
    def test_total_events(self, sample_df):
        stats = summary_stats(sample_df)
        assert stats["total_events"] == 4

    def test_total_fatalities(self, sample_df):
        stats = summary_stats(sample_df)
        assert stats["total_fatalities"] == 20

    def test_empty_df(self):
        stats = summary_stats(pd.DataFrame())
        assert stats["total_events"] == 0


class TestDfToMarkdown:
    def test_returns_string(self, sample_df):
        result = df_to_markdown(sample_df)
        assert isinstance(result, str)
        assert "|" in result

    def test_empty_df_returns_message(self):
        result = df_to_markdown(pd.DataFrame())
        assert "No data" in result
