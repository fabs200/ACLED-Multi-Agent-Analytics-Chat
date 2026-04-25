"""
Query Parser Agent.

Converts a natural-language user question into structured ACLED API parameters
using an LLM function-call / structured output.
"""
from __future__ import annotations

import json
from typing import Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import settings
from logger.logger import get_logger

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are a query parser for the ACLED conflict database.
Extract structured query parameters from the user's question.

Return a JSON object with these keys (omit keys that are not mentioned):
- country: string or list of strings (exact country name as in ACLED, e.g. "Ukraine", "Nigeria")
- year: integer (single year)
- year_range: [start_year, end_year] for multi-year queries (use instead of year)
- event_date_range: ["YYYY-MM-DD", "YYYY-MM-DD"] for specific date ranges
- event_type: string filter (e.g. "Battles", "Protests", "Explosions/Remote violence")
- disorder_type: string filter (e.g. "Political violence", "Demonstrations")
- question_type: one of ["count", "fatalities", "timeline", "breakdown", "summary"]
- fields: list of ACLED fields to retrieve (always include ["event_date","event_type","country","fatalities","disorder_type"])

question_type guide:
- count: "how many events"
- fatalities: "how many deaths / fatalities / killed"
- timeline: "over time / trend / monthly / per year"
- breakdown: "by type / breakdown / which event types"
- summary: general overview, multiple stats

Only return valid JSON. No explanation."""


def parse_query(question: str) -> dict[str, Any]:
    """
    Parse a natural-language question into ACLED query parameters.

    Parameters
    ----------
    question:
        The user's question in natural language.

    Returns
    -------
    Dict with parsed parameters. Always contains at least ``question_type``.
    """
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=question),
    ]

    logger.info("QueryParser: parsing question — %s", question[:120])
    response = llm.invoke(messages)
    raw = response.content.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        params = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.warning("QueryParser: JSON parse failed (%s), using fallback", exc)
        params = {"question_type": "summary"}

    # Ensure fields always contains the minimum required set
    default_fields = ["event_date", "event_type", "country", "fatalities", "disorder_type", "year"]
    user_fields = params.get("fields", [])
    merged = list(dict.fromkeys(default_fields + user_fields))
    params["fields"] = merged
    params.setdefault("question_type", "summary")

    logger.info("QueryParser: result — %s", params)
    return params
