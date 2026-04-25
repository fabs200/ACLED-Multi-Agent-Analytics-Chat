"""
Synthesizer Agent.

Combines structured analysis results (from Analyst) with the user's original
question and generates a coherent natural-language answer via LLM.
"""
from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import settings
from tools.data_utils import df_to_markdown
from logger.logger import get_logger

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are an expert analyst for the ACLED conflict database.
You will receive:
1. The user's original question
2. A structured summary of analysis results (stats + optional data table)

Write a concise, factual, and informative answer in plain English.
- Refer to specific numbers from the data
- Be neutral and analytical in tone (appropriate for a foreign policy / diplomatic context)
- Keep the answer under 200 words
- Do NOT include the table — it will be displayed separately
- If there is no data, say so clearly and suggest refining the query
"""


def synthesize(question: str, analysis: dict[str, Any]) -> str:
    """
    Generate a natural-language answer from analysis results.

    Parameters
    ----------
    question:
        The original user question.
    analysis:
        Output from ``analyst.analyse``.

    Returns
    -------
    Markdown-formatted answer string.
    """
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0.2,
    )

    summary = analysis.get("summary", {})
    table = analysis.get("table")
    table_title = analysis.get("table_title", "")

    table_preview = ""
    if table is not None and not table.empty:
        table_preview = f"\n\nTable — {table_title}:\n{df_to_markdown(table, max_rows=10)}"

    context = (
        f"Summary stats: {summary}"
        f"{table_preview}"
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Question: {question}\n\nData:\n{context}"),
    ]

    logger.info("Synthesizer: generating answer for question — %s", question[:120])
    response = llm.invoke(messages)
    answer = response.content.strip()
    logger.info("Synthesizer: answer generated (%d chars)", len(answer))
    return answer
