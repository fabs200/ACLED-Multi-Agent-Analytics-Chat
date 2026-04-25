"""
Streamlit Chat UI for the ACLED Multi-Agent Analytics Chat.
"""
import streamlit as st
import pandas as pd

from agents.orchestrator import run_pipeline
from tools.data_utils import df_to_markdown
from logger.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="ACLED Multi-Agent Analytics Chat",
    page_icon="🌍",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🌍 ACLED Analytics")
    st.markdown(
        "**Multi-Agent Chat** powered by [LangGraph](https://github.com/langchain-ai/langgraph) "
        "& [ACLED API](https://acleddata.com)."
    )
    st.divider()
    st.markdown("### Example questions")
    examples = [
        "How many conflict events were there in Ukraine in 2023?",
        "What are the fatalities by country in the Middle East in 2024?",
        "Show me the trend of protests in Sudan over 2022 and 2023.",
        "Give me a breakdown of event types in Nigeria in 2023.",
        "Summarize conflict in Somalia in 2022.",
    ]
    for ex in examples:
        if st.button(ex, key=ex, use_container_width=True):
            st.session_state["prefill"] = ex

    st.divider()
    if st.button("🗑 Clear chat", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state.pop("prefill", None)
        st.rerun()

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = []

# ---------------------------------------------------------------------------
# Chat heading
# ---------------------------------------------------------------------------
st.title("ACLED Multi-Agent Analytics Chat")
st.caption(
    "Ask questions about global conflict events, protests, fatalities, and more. "
    "Data sourced from the [ACLED database](https://acleddata.com)."
)

# ---------------------------------------------------------------------------
# Render existing messages
# ---------------------------------------------------------------------------
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("table") is not None:
            table: pd.DataFrame = msg["table"]
            if not table.empty:
                st.markdown(f"**{msg.get('table_title', 'Results')}**")
                st.dataframe(table, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
prefill = st.session_state.pop("prefill", "")
user_input = st.chat_input("Ask about conflict data…", key="chat_input") or prefill

if user_input:
    # Show user message
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Run pipeline
    with st.chat_message("assistant"):
        with st.spinner("Querying ACLED data and analysing…"):
            logger.info("UI: received question — %s", user_input[:120])
            try:
                state = run_pipeline(user_input)
            except Exception as exc:
                logger.error("UI: pipeline raised uncaught exception: %s", exc)
                state = {
                    "answer": f"⚠️ Unexpected error: {exc}",
                    "analysis": {"table": pd.DataFrame(), "table_title": ""},
                }

        answer: str = state.get("answer", "No answer generated.")
        analysis = state.get("analysis") or {}
        table: pd.DataFrame = analysis.get("table", pd.DataFrame())
        table_title: str = analysis.get("table_title", "")

        st.markdown(answer)

        if table is not None and not table.empty:
            st.markdown(f"**{table_title}**")
            st.dataframe(table, use_container_width=True, hide_index=True)

    # Persist assistant message
    st.session_state["messages"].append(
        {
            "role": "assistant",
            "content": answer,
            "table": table if table is not None else pd.DataFrame(),
            "table_title": table_title,
        }
    )
