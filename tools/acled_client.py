"""
ACLED OAuth2 HTTP client.

Handles token acquisition, automatic refresh, and paginated GET requests
against the ACLED REST API.
"""
import time
from typing import Any

import requests

from config.settings import settings
from logger.logger import get_logger

logger = get_logger(__name__)

_token_cache: dict[str, Any] = {
    "access_token": None,
    "refresh_token": None,
    "expires_at": 0.0,
}


def _fetch_token(grant_type: str = "password", refresh_token: str | None = None) -> None:
    """Fetch or refresh an OAuth2 Bearer token and store it in the cache."""
    data: dict[str, str] = {
        "grant_type": grant_type,
        "client_id": "acled",
        "scope": "authenticated",
    }
    if grant_type == "password":
        data["username"] = settings.acled_email
        data["password"] = settings.acled_password
    else:
        if not refresh_token:
            raise ValueError("refresh_token required for grant_type=refresh_token")
        data["refresh_token"] = refresh_token

    logger.info("Requesting ACLED OAuth2 token (grant_type=%s)", grant_type)
    response = requests.post(
        settings.acled_token_url,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=data,
        timeout=30,
    )
    response.raise_for_status()
    token_data = response.json()

    _token_cache["access_token"] = token_data["access_token"]
    _token_cache["refresh_token"] = token_data.get("refresh_token")
    # expires_in is in seconds; subtract 60 s buffer
    _token_cache["expires_at"] = time.monotonic() + token_data.get("expires_in", 86400) - 60
    logger.info("ACLED token acquired, valid for ~%ds", token_data.get("expires_in", 86400))


def _get_valid_token() -> str:
    """Return a valid Bearer token, refreshing or re-authenticating as needed."""
    now = time.monotonic()
    if _token_cache["access_token"] and now < _token_cache["expires_at"]:
        return _token_cache["access_token"]

    if _token_cache["refresh_token"]:
        try:
            _fetch_token(grant_type="refresh_token", refresh_token=_token_cache["refresh_token"])
            return _token_cache["access_token"]
        except requests.HTTPError as exc:
            logger.warning("Token refresh failed (%s), re-authenticating...", exc)

    _fetch_token(grant_type="password")
    return _token_cache["access_token"]


def query_acled(params: dict[str, Any], max_pages: int = 5) -> list[dict[str, Any]]:
    """
    Execute a paginated GET request against the ACLED /read endpoint.

    Parameters
    ----------
    params:
        Query parameters as a dict (country, year, event_date, fields, etc.).
        Do not include ``_format`` or ``page`` — these are managed internally.
    max_pages:
        Safety cap on the number of pages to fetch (default 5 → up to 25 000 rows).

    Returns
    -------
    List of event dicts.
    """
    token = _get_valid_token()
    headers = {"Authorization": f"Bearer {token}"}
    base_params = {"_format": "json", "limit": 5000, **params}

    all_rows: list[dict[str, Any]] = []

    for page in range(1, max_pages + 1):
        page_params = {**base_params, "page": page}
        logger.debug("ACLED GET page=%d params=%s", page, {k: v for k, v in page_params.items() if k not in ("_format",)})

        response = requests.get(
            settings.acled_base_url,
            headers=headers,
            params=page_params,
            timeout=60,
        )

        if not response.ok:
            # Try to extract a meaningful ACLED error message from the JSON body
            try:
                err_body = response.json()
                detail = err_body.get("message") or err_body.get("error") or err_body.get("error_description") or str(err_body)
            except Exception:
                detail = response.text[:300]
            raise RuntimeError(
                f"ACLED API returned HTTP {response.status_code}.\n"
                f"Detail: {detail}\n\n"
                "Common causes:\n"
                "  • Consent not accepted — log in at https://acleddata.com and accept any prompts\n"
                "  • Profile incomplete — fill in all required fields in myACLED\n"
                "  • Account lacks API access group — contact access@acleddata.com"
            )

        body = response.json()

        if body.get("status") != 200:
            raise RuntimeError(f"ACLED API error: {body.get('status')} — {body.get('error', 'unknown')}")

        rows = body.get("data", [])
        all_rows.extend(rows)
        logger.info("ACLED page=%d fetched %d rows (total so far: %d)", page, len(rows), len(all_rows))

        if len(rows) < 5000:
            # Last page reached
            break

    return all_rows
