"""
Care Value Navigator — Databricks App
Chat panel calls the attached Genie Agent; any tabular result Genie returns
is rendered as a comparison table below the chat, so the view is always
downstream of Genie's answer (never a parallel dashboard query).
"""

import os
import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient

st.set_page_config(page_title="Care Value Navigator", layout="wide")

# ---------------------------------------------------------------------------
# Genie Agent connection — GENIE_SPACE_ID is injected automatically when you
# attach the Genie Agent as a resource to this app in the Databricks Apps UI.
# ---------------------------------------------------------------------------
SPACE_ID = os.getenv("GENIE_SPACE_ID")
w = WorkspaceClient()

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None
if "history" not in st.session_state:
    st.session_state.history = []  # list of {"role": "user"/"assistant", "content": str}
if "last_df" not in st.session_state:
    st.session_state.last_df = None


def extract_dataframe(genie_message, space_id: str) -> pd.DataFrame | None:
    """Pull the first query attachment's result set out of a Genie message, if any."""
    query_attachment = next(
        (a for a in (genie_message.attachments or []) if a.query), None
    )
    if query_attachment is None:
        return None

    result = w.genie.get_message_attachment_query_result(
        space_id=space_id,
        conversation_id=genie_message.conversation_id,
        message_id=genie_message.message_id,
        attachment_id=query_attachment.attachment_id,
    ).statement_response

    columns = [c.name for c in result.manifest.schema.columns]
    rows = result.result.data_array or []
    return pd.DataFrame(rows, columns=columns)


def extract_text(genie_message) -> str:
    text_attachment = next(
        (a for a in (genie_message.attachments or []) if a.text), None
    )
    return text_attachment.text.content if text_attachment else "(no text response)"


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.title("🏥 Care Value Navigator")
st.caption(
    "Ask about hospital cost and quality using public CMS data. "
    "Genie answers your question; the comparison view below reflects exactly what it returned."
)


@st.fragment
def chat_section(question: str | None):
    """
    History rendering and response generation are scoped in a fragment so
    only this reruns on a new question — the title/caption stay static and
    there's no stale-frame flicker. st.chat_input itself must stay OUTSIDE
    this fragment (in the main script body) or Streamlit won't pin it to
    the bottom of the page — that's a documented Streamlit constraint, not
    a choice.
    """
    for msg in st.session_state.history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question:
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Asking Genie..."):
                try:
                    if st.session_state.conversation_id is None:
                        genie_message = w.genie.start_conversation_and_wait(
                            space_id=SPACE_ID, content=question
                        )
                        st.session_state.conversation_id = genie_message.conversation_id
                    else:
                        genie_message = w.genie.create_message_and_wait(
                            space_id=SPACE_ID,
                            conversation_id=st.session_state.conversation_id,
                            content=question,
                        )
                except Exception as e:
                    st.error(f"Genie failed to answer this question: {e}")
                    st.stop()

                answer_text = extract_text(genie_message)
                st.markdown(answer_text)
                st.session_state.history.append({"role": "assistant", "content": answer_text})

                df = extract_dataframe(genie_message, SPACE_ID)
                st.session_state.last_df = df

    # -----------------------------------------------------------------
    # Comparison view — rendered from the last Genie result only. Kept
    # inside the fragment so it updates in the same scoped rerun.
    # -----------------------------------------------------------------
    if st.session_state.last_df is not None and not st.session_state.last_df.empty:
        st.divider()
        st.subheader("Comparison")
        df = st.session_state.last_df
        st.dataframe(df, use_container_width=True)

        if "state" in [c.lower() for c in df.columns]:
            state_col = next(c for c in df.columns if c.lower() == "state")
            numeric_cols = df.select_dtypes(include="number").columns
            if len(numeric_cols) > 0:
                st.bar_chart(df, x=state_col, y=numeric_cols[0])


# chat_input MUST be called here, in the main script body — not inside the
# fragment above — for Streamlit to pin it to the bottom of the page.

EXAMPLE_QUESTIONS = [
    "Which hospitals in Texas have the highest overall rating?",
    "Show hospitals in Florida with both a high overall rating and below-average cost for hip replacement.",
    "Compare cost and readmission rate for the top 5 hospitals by discharge volume for DRG 470 in Texas.",
    "Which ownership type (nonprofit, for-profit, government) has the best average quality scores?",
]

example_clicked = None
if not st.session_state.history:
    st.write("**Try an example:**")
    cols = st.columns(len(EXAMPLE_QUESTIONS))
    for col, q in zip(cols, EXAMPLE_QUESTIONS):
        if col.button(q, use_container_width=True):
            example_clicked = q

new_question = st.chat_input("e.g. Which hospitals in Texas have the highest overall rating?")
chat_section(new_question or example_clicked)
