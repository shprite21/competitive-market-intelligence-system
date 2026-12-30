"""Shared workspace navigation."""

import streamlit as st


def render_workspace_toggle(current: str) -> None:
    pages = {
        "Overview": "app.py",
        "Financial intelligence": "pages/2_Financial_Intelligence.py",
        "Signals": "pages/3_Signals.py",
    }
    columns = st.columns([1, 3, 1])
    with columns[1]:
        selected = st.segmented_control(
            "Workspace",
            list(pages),
            default=current,
            required=True,
            selection_mode="single",
            label_visibility="collapsed",
            width="stretch",
        )
    if selected != current:
        st.switch_page(pages[selected])
