"""Streamlit session-state management for the cleaning workflow.

Keeps the original DataFrame immutable, tracks the current working
DataFrame, a readable transformation history, and the previous states
needed for undo. State is keyed on the uploaded file's content and
selected sheet, so switching files or sheets resets everything.
"""

from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from src.cleaning import CleaningResult


def compute_file_key(file_bytes: bytes, sheet_name: str | None) -> str:
    digest = hashlib.md5(file_bytes).hexdigest()
    return f"{digest}:{sheet_name or ''}"


def ensure_session_state(df: pd.DataFrame, file_key: str) -> None:
    """Reset cleaning state only when the file/sheet actually changed."""
    if st.session_state.get("file_key") != file_key:
        st.session_state.file_key = file_key
        st.session_state.original_df = df.copy()
        st.session_state.working_df = df.copy()
        st.session_state.history = []
        st.session_state.undo_stack = []


def apply_transformation(result: CleaningResult) -> None:
    st.session_state.undo_stack.append(st.session_state.working_df)
    st.session_state.working_df = result.dataframe
    st.session_state.history.append(result.message)


def undo_last() -> None:
    if st.session_state.undo_stack:
        st.session_state.working_df = st.session_state.undo_stack.pop()
        st.session_state.history.pop()


def reset_to_original() -> None:
    st.session_state.working_df = st.session_state.original_df.copy()
    st.session_state.history = []
    st.session_state.undo_stack = []
