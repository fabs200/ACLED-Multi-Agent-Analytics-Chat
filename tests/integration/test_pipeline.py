"""
Integration test for the full multi-agent pipeline.

Mocks the ACLED API HTTP call and the OpenAI LLM so the test runs
without real credentials and verifies the complete graph executes correctly.
"""
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Mock helpers
# ---------------------------------------------------------------------------

MOCK_ACLED_ROWS = [
    {"event_date": "2023-03-01", "country": "Ukraine", "event_type": "Battles",
     "fatalities": "8", "disorder_type": "Political violence", "year": "2023"},
    {"event_date": "2023-06-15", "country": "Ukraine", "event_type": "Protests",
     "fatalities": "0", "disorder_type": "Demonstrations", "year": "2023"},
    {"event_date": "2023-09-20", "country": "Ukraine", "event_type": "Explosions/Remote violence",
     "fatalities": "15", "disorder_type": "Political violence", "year": "2023"},
]

MOCK_ACLED_RESPONSE = {
    "status": 200,
    "data": MOCK_ACLED_ROWS,
    "count": len(MOCK_ACLED_ROWS),
}

MOCK_LLM_PARSE_RESPONSE = '{"country": "Ukraine", "year": 2023, "question_type": "count"}'
MOCK_LLM_SYNTH_RESPONSE = "In 2023, there were 3 conflict events recorded in Ukraine with a total of 23 fatalities."


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestFullPipeline:
    @patch("tools.acled_client.requests.post")
    @patch("tools.acled_client.requests.get")
    @patch("langchain_openai.ChatOpenAI.invoke")
    def test_pipeline_returns_answer(self, mock_llm, mock_acled_get, mock_acled_token):
        """Full pipeline: QueryParser → ACLEDApi → Analyst → Synthesizer."""
        # Mock OAuth token
        mock_token_resp = MagicMock()
        mock_token_resp.status_code = 200
        mock_token_resp.json.return_value = {
            "access_token": "mock-token",
            "refresh_token": "mock-refresh",
            "expires_in": 86400,
        }
        mock_acled_token.return_value = mock_token_resp

        # Mock ACLED data response
        mock_data_resp = MagicMock()
        mock_data_resp.raise_for_status.return_value = None
        mock_data_resp.json.return_value = MOCK_ACLED_RESPONSE
        mock_acled_get.return_value = mock_data_resp

        # Mock LLM: first call = query parser, second call = synthesizer
        parse_msg = MagicMock()
        parse_msg.content = MOCK_LLM_PARSE_RESPONSE
        synth_msg = MagicMock()
        synth_msg.content = MOCK_LLM_SYNTH_RESPONSE
        mock_llm.side_effect = [parse_msg, synth_msg]

        from agents.orchestrator import run_pipeline
        state = run_pipeline("How many events in Ukraine in 2023?")

        assert "answer" in state
        assert len(state["answer"]) > 0
        assert state.get("error", "") == ""

    @patch("tools.acled_client.requests.post")
    @patch("tools.acled_client.requests.get")
    @patch("langchain_openai.ChatOpenAI.invoke")
    def test_pipeline_handles_empty_api_response(self, mock_llm, mock_acled_get, mock_acled_token):
        """Pipeline should not crash if ACLED returns 0 rows."""
        mock_token_resp = MagicMock()
        mock_token_resp.status_code = 200
        mock_token_resp.json.return_value = {
            "access_token": "mock-token",
            "refresh_token": None,
            "expires_in": 86400,
        }
        mock_acled_token.return_value = mock_token_resp

        mock_data_resp = MagicMock()
        mock_data_resp.raise_for_status.return_value = None
        mock_data_resp.json.return_value = {"status": 200, "data": [], "count": 0}
        mock_acled_get.return_value = mock_data_resp

        parse_msg = MagicMock()
        parse_msg.content = '{"country": "Atlantis", "year": 2023, "question_type": "count"}'
        synth_msg = MagicMock()
        synth_msg.content = "No conflict data found for Atlantis in 2023."
        mock_llm.side_effect = [parse_msg, synth_msg]

        from agents.orchestrator import run_pipeline
        state = run_pipeline("Any events in Atlantis in 2023?")

        assert "answer" in state
        assert state.get("error", "") == ""
