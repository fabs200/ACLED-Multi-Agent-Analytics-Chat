"""
Unit tests for tools/acled_client.py
Tests token fetching and query logic using mocked HTTP calls.
"""
import time
import pytest
import requests

from unittest.mock import MagicMock, patch
import tools.acled_client as client_module


@pytest.fixture(autouse=True)
def reset_token_cache():
    """Reset the module-level token cache before each test."""
    client_module._token_cache["access_token"] = None
    client_module._token_cache["refresh_token"] = None
    client_module._token_cache["expires_at"] = 0.0
    yield


class TestFetchToken:
    def test_successful_password_grant(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "test-token-abc",
            "refresh_token": "refresh-xyz",
            "expires_in": 86400,
        }

        with patch("tools.acled_client.requests.post", return_value=mock_response) as mock_post:
            client_module._fetch_token(grant_type="password")

        mock_post.assert_called_once()
        assert client_module._token_cache["access_token"] == "test-token-abc"
        assert client_module._token_cache["refresh_token"] == "refresh-xyz"
        assert client_module._token_cache["expires_at"] > time.monotonic()

    def test_failed_request_raises(self):
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.HTTPError("401 Unauthorized")

        with patch("tools.acled_client.requests.post", return_value=mock_response):
            with pytest.raises(requests.HTTPError):
                client_module._fetch_token(grant_type="password")

    def test_refresh_token_grant_requires_token(self):
        with pytest.raises(ValueError, match="refresh_token required"):
            client_module._fetch_token(grant_type="refresh_token", refresh_token=None)


class TestGetValidToken:
    def test_returns_cached_token_when_valid(self):
        client_module._token_cache["access_token"] = "cached-token"
        client_module._token_cache["expires_at"] = time.monotonic() + 3600

        with patch("tools.acled_client._fetch_token") as mock_fetch:
            token = client_module._get_valid_token()
            mock_fetch.assert_not_called()

        assert token == "cached-token"

    def test_fetches_new_token_when_expired(self):
        client_module._token_cache["access_token"] = "old-token"
        client_module._token_cache["expires_at"] = time.monotonic() - 1  # expired

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "fresh-token",
            "refresh_token": None,
            "expires_in": 86400,
        }

        with patch("tools.acled_client.requests.post", return_value=mock_response):
            token = client_module._get_valid_token()

        assert token == "fresh-token"
