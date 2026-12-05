from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from powerbi_data import (
    POWERBI_DATA_DIR,
    POWERBI_TABLES,
    PowerBIDataError,
    load_powerbi_data,
)


st.set_page_config(
    page_title="PhonePe Pulse Analytics",
    page_icon=":material/account_balance_wallet:",
    layout="wide",
)

pages = [
    st.Page(
        "app_pages/transactions.py",
        title="Transaction overview",
        icon=":material/payments:",
        help=(
            "Explore transaction amount and count by category, state, and quarter "
            "using the Power BI transaction model."
        ),
        default=True,
    ),
    st.Page(
        "app_pages/users.py",
        title="User and device analysis",
        icon=":material/devices:",
        help=(
            "Compare device-brand counts and state-level registered users and app "
            "opens from the Power BI user model."
        ),
    ),
    st.Page(
        "app_pages/insurance.py",
        title="Insurance analysis",
        icon=":material/health_and_safety:",
        help=(
            "Review insurance amount and count by state and quarter from the "
            "Power BI insurance model."
        ),
    ),
    st.Page(
        "app_pages/market_expansion.py",
        title="Transaction market expansion",
        icon=":material/leaderboard:",
        help=(
            "Compare district and state transaction activity to explore market "
            "expansion opportunities."
        ),
    ),
    st.Page(
        "app_pages/user_engagement.py",
        title="User engagement and growth",
        icon=":material/trending_up:",
        help=(
            "Explore district and state registrations and app opens over time "
            "using the Power BI user map model."
        ),
    ),
]
page = st.navigation(pages, position="top")


def _powerbi_file_signature() -> tuple[tuple[str, int, int], ...]:
    signature = []
    for table in POWERBI_TABLES.values():
        path = POWERBI_DATA_DIR / f"{table}.csv"
        if path.is_file():
            stat = path.stat()
            signature.append((path.name, stat.st_mtime_ns, stat.st_size))
        else:
            signature.append((path.name, 0, 0))
    return tuple(signature)


@st.cache_data(show_spinner="Loading Power BI report data...")
def _load_cached_data(
    file_signature: tuple[tuple[str, int, int], ...],
) -> dict[str, list[dict[str, Any]]]:
    del file_signature
    return load_powerbi_data()


try:
    report_data = _load_cached_data(_powerbi_file_signature())
except PowerBIDataError as exc:
    st.error(str(exc), title="Power BI dataset unavailable")
    st.stop()

st.session_state["powerbi_data"] = report_data
with st.sidebar:
    st.header("PhonePe Pulse")
    st.caption("Analysis pages follow the layout and fields in PhonePay.pbix.")
    st.badge("Power BI model snapshot", icon=":material/dataset:", color="violet")
    pbix_path = Path(__file__).with_name("PhonePay.pbix")
    if pbix_path.is_file():
        st.download_button(
            "Download Power BI report",
            data=pbix_path.read_bytes(),
            file_name=pbix_path.name,
            mime="application/octet-stream",
            icon=":material/download:",
        )

page.run()
