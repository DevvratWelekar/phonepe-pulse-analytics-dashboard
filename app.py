from __future__ import annotations

import csv
import io
from collections import defaultdict
from pathlib import Path
from typing import Any

import pyarrow as pa
import streamlit as st

from dashboard_utils import (
    METRIC_COLUMNS,
    STATE_LABELS,
    build_history,
    format_compact_count,
    format_inr,
    period_value,
    state_map_chart_options,
)
from phonepe_data import DataSourceError, growth_rate, load_pulse_data


st.set_page_config(
    page_title="PhonePe Pulse | India payments",
    page_icon=":material/account_balance_wallet:",
    layout="wide",
)

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("PhonePe Pulse", icon=":material/account_balance_wallet:")
    st.badge("Open dataset", icon=":material/public:", color="violet")
st.caption(
    "India's digital payments landscape · Explore transactions, user activity, "
    "state-level patterns, and growth."
)


@st.cache_data(
    ttl=24 * 60 * 60,
    show_spinner="Refreshing PhonePe Pulse data...",
)
def load_dashboard_data() -> dict[str, list[dict[str, Any]]]:
    return load_pulse_data()


try:
    with st.spinner("Loading the latest available PhonePe Pulse data..."):
        pulse = load_dashboard_data()
except DataSourceError as exc:
    st.error(
        f"{exc} No sample or estimated values are substituted.",
        title="PhonePe Pulse data unavailable",
    )
    st.stop()

available_years = sorted(
    {row["year"] for row in pulse["transactions"]}
    & {row["year"] for row in pulse["users"]},
    reverse=True,
)
if not available_years:
    st.error("No overlapping transaction and user data periods were found.")
    st.stop()

with st.sidebar:
    st.header("Explore the data")
    st.caption("Choose a period, geography, and measure.")
    st.markdown("**Time period**")
    lens = st.selectbox("Data view", ["Transactions", "Users"])
    year = st.selectbox("Year", available_years)
    available_quarters = sorted(
        {
            row["quarter"]
            for key in ("transactions", "users")
            for row in pulse[key]
            if row["year"] == year
        }
    )
    quarter = st.selectbox(
        "Quarter",
        available_quarters,
        index=len(available_quarters) - 1,
        format_func=lambda value: f"Q{value}",
    )
    st.markdown("**Geography**")
    geography = st.selectbox("Geographic scope", ["India", "Selected state"])
    state_labels = list(STATE_LABELS.values())
    state_label = st.selectbox(
        "Focus state",
        state_labels,
        index=state_labels.index("Maharashtra"),
        disabled=geography == "India",
    )
    selected_state = (
        next(
            slug for slug, label in STATE_LABELS.items() if label == state_label
        )
        if geography == "Selected state"
        else None
    )
    st.markdown("**Measures and trends**")
    metric_options = (
        ["Transaction count", "Transaction value"]
        if lens == "Transactions"
        else ["Registered users", "App opens"]
    )
    metric = st.selectbox("Primary measure", metric_options)
    category_options = (
        ["All categories"]
        + sorted({row["category"] for row in pulse["transactions"]})
        if lens == "Transactions"
        else ["All device brands"]
        + sorted({row["brand"] for row in pulse["devices"]})
    )
    category = st.selectbox("Payment category / device brand", category_options)
    frequency = st.selectbox("Trend interval", ["Quarterly", "Annual"])
    comparison = st.selectbox(
        "Growth comparison", ["Year over year", "Previous quarter"]
    )
    ranking_metric = st.selectbox(
        "Rank states by",
        ["Transaction count", "Transaction value", "Registered users", "App opens"],
    )
    top_n = st.selectbox("States to show", [5, 10, 15, 20], index=1)

if lens == "Transactions" and selected_state and category != "All categories":
    st.caption(
        "State transaction totals include all payment categories; the category "
        "selection filters the national category breakdown."
    )
if lens == "Users" and selected_state and category != "All device brands":
    st.caption(
        "Device brand breakdowns are published for India only; state-level user "
        "metrics are not filtered by device brand."
    )

with st.container(horizontal=True, vertical_alignment="center"):
    st.badge(f"{year} · Q{quarter}", icon=":material/calendar_month:", color="violet")
    st.badge(
        STATE_LABELS.get(selected_state, "India"),
        icon=":material/location_on:",
        color="blue",
    )

st.subheader("Performance overview")
metric_value = period_value(
    lens, metric, year, quarter, selected_state, pulse, category
)
if comparison == "Year over year":
    previous_year, previous_quarter = year - 1, quarter
else:
    previous_year, previous_quarter = (
        (year - 1, 4) if quarter == 1 else (year, quarter - 1)
    )
previous_value = (
    period_value(
        lens,
        metric,
        previous_year,
        previous_quarter,
        selected_state,
        pulse,
        category,
    )
    if previous_year >= 2018
    else None
)
delta = (
    growth_rate(metric_value, previous_value)
    if previous_value is not None
    else None
)
history = build_history(
    lens, metric, selected_state, pulse, category, frequency, year, quarter
)
if len(history) > 1 and history[0]["value"] > 0 and history[-1]["value"] > 0:
    first, last = history[0], history[-1]
    year_span = max(
        0.25,
        (
            (last["year"] - first["year"]) * 4
            + last["quarter"]
            - first["quarter"]
        )
        / 4,
    )
    cagr = (last["value"] / first["value"]) ** (1 / year_span) - 1
else:
    cagr = None

state_transactions = [
    row
    for row in pulse["state_transactions"]
    if row["year"] == year and row["quarter"] == quarter
]
state_users = [
    row
    for row in pulse["state_users"]
    if row["year"] == year and row["quarter"] == quarter
]
tx_by_state = {row["state"]: row for row in state_transactions}
users_by_state = {row["state"]: row for row in state_users}
state_snapshot = []
for state in sorted(set(tx_by_state) | set(users_by_state)):
    transaction = tx_by_state.get(state, {})
    user = users_by_state.get(state, {})
    state_snapshot.append(
        {
            "state": state,
            "state_name": STATE_LABELS.get(state, state.replace("-", " ").title()),
            "transaction_count": transaction.get("transaction_count", 0),
            "transaction_value": transaction.get("transaction_value", 0),
            "registered_users": user.get("registered_users", 0),
            "app_opens": user.get("app_opens", 0),
        }
    )

display_value = (
    format_inr(metric_value)
    if metric == "Transaction value"
    else format_compact_count(metric_value)
)
metric_cards = [
    (
        metric,
        display_value,
        f"{delta:+.1f}%" if delta is not None else None,
        comparison.lower() if delta is not None else None,
    )
]
if lens == "Transactions":
    other_metric = (
        "Transaction value"
        if metric == "Transaction count"
        else "Transaction count"
    )
    other_value = period_value(
        lens, other_metric, year, quarter, selected_state, pulse, category
    )
    metric_cards.append(
        (
            "Transaction value" if other_metric == "Transaction value" else "Transactions",
            format_inr(other_value)
            if other_metric == "Transaction value"
            else format_compact_count(other_value),
            None,
            None,
        )
    )
    registered_users = period_value(
        "Users",
        "Registered users",
        year,
        quarter,
        selected_state,
        pulse,
        category,
    )
    metric_cards.append(
        ("Registered users", format_compact_count(registered_users), None, None)
    )
else:
    secondary_metric = (
        "App opens" if metric == "Registered users" else "Registered users"
    )
    secondary_value = period_value(
        "Users",
        secondary_metric,
        year,
        quarter,
        selected_state,
        pulse,
        category,
    )
    metric_cards.append(
        (secondary_metric, format_compact_count(secondary_value), None, None)
    )
    if metric_value > 0 and secondary_metric == "App opens":
        metric_cards.append(
            (
                "App opens per registered user",
                f"{secondary_value / metric_value:.1f}×",
                None,
                None,
            )
        )
    else:
        metric_cards.append(
            (
                "States with activity",
                format_compact_count(len(state_snapshot)),
                None,
                None,
            )
        )
metric_cards.append(
    (
        "Annualized growth",
        f"{cagr * 100:+.1f}%" if cagr is not None else "—",
        None,
        None,
    )
)

for column, card in zip(st.columns(len(metric_cards), gap="medium"), metric_cards):
    with column:
        st.metric(
            card[0],
            card[1],
            card[2],
            delta_description=card[3],
            border=True,
            height="stretch",
        )

if lens == "Transactions" and metric == "Transaction value":
    st.caption(
        "Transaction value represents payment value processed (GMV); the dataset "
        "does not report PhonePe's revenue."
    )

st.subheader("Trends and activity")
chart_column, breakdown_column = st.columns([1.35, 1], gap="large")
with chart_column:
    with st.container(border=True):
        st.subheader(f"{metric} over time")
        st.caption(
            "Quarterly movement"
            if frequency == "Quarterly"
            else "Annual movement"
        )
        if history:
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": 65, "right": 24, "top": 30, "bottom": 60},
                    "xAxis": {
                        "type": "category",
                        "data": [point["period"] for point in history],
                        "axisLabel": {"rotate": 35},
                    },
                    "yAxis": {"type": "value", "name": metric},
                    "series": [
                        {
                            "name": metric,
                            "type": "line",
                            "smooth": True,
                            "showSymbol": False,
                            "areaStyle": {"opacity": 0.1},
                            "itemStyle": {"color": "#5F259F"},
                            "data": [point["value"] for point in history],
                        }
                    ],
                },
                height=360,
                alt=(
                    f"{metric} trend for "
                    f"{state_label if selected_state else 'India'} through "
                    f"{year} Q{quarter}"
                ),
            )
        else:
            st.info("No time-series values are available for this selection.")

with breakdown_column:
    with st.container(border=True):
        st.subheader(
            "Payment categories"
            if lens == "Transactions"
            else "Registered users by device"
        )
        if lens == "Transactions":
            category_rows = [
                row
                for row in pulse["transactions"]
                if row["year"] == year and row["quarter"] == quarter
            ]
            if category != "All categories":
                category_rows = [
                    row for row in category_rows if row["category"] == category
                ]
            category_totals: dict[str, float] = defaultdict(float)
            for row in category_rows:
                category_totals[row["category"]] += float(
                    row.get(METRIC_COLUMNS[metric], 0)
                )
            sorted_categories = sorted(
                category_totals.items(), key=lambda item: item[1]
            )
            if sorted_categories:
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "grid": {"left": 20, "right": 20, "top": 18, "bottom": 70},
                        "xAxis": {
                            "type": "category",
                            "data": [item[0] for item in sorted_categories],
                            "axisLabel": {"rotate": 30, "interval": 0},
                        },
                        "yAxis": {"type": "value", "name": metric},
                        "series": [
                            {
                                "type": "bar",
                                "data": [item[1] for item in sorted_categories],
                                "itemStyle": {"color": "#8B5CF6"},
                            }
                        ],
                    },
                    height=360,
                    alt="PhonePe transaction activity by payment category",
                )
            else:
                st.info("No payment-category data is available for this period.")
        else:
            device_rows = [
                row
                for row in pulse["devices"]
                if row["year"] == year and row["quarter"] == quarter
            ]
            if category != "All device brands":
                device_rows = [
                    row for row in device_rows if row["brand"] == category
                ]
            device_totals: dict[str, float] = defaultdict(float)
            for row in device_rows:
                device_totals[row["brand"]] += float(row["user_count"])
            top_devices = sorted(
                device_totals.items(), key=lambda item: item[1]
            )[:10]
            if top_devices:
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "grid": {"left": 20, "right": 20, "top": 18, "bottom": 65},
                        "xAxis": {
                            "type": "category",
                            "data": [item[0] for item in top_devices],
                            "axisLabel": {"rotate": 30, "interval": 0},
                        },
                        "yAxis": {"type": "value", "name": "Registered users"},
                        "series": [
                            {
                                "type": "bar",
                                "data": [item[1] for item in top_devices],
                                "itemStyle": {"color": "#8B5CF6"},
                            }
                        ],
                    },
                    height=360,
                    alt="Registered PhonePe users by device brand",
                )
            else:
                st.info(
                    "PhonePe does not publish device-brand breakdowns for this "
                    "period. Registered-user totals are still available."
                )

rank_column = METRIC_COLUMNS[ranking_metric]
ranked_states = sorted(
    state_snapshot, key=lambda row: row[rank_column], reverse=True
)[:top_n]

st.subheader("Geographic activity")
map_column, ranking_column = st.columns([1.2, 1], gap="large")
with map_column:
    with st.container(border=True):
        st.subheader("State-level activity")
        st.caption("Bubble size reflects the selected measure.")
        map_rows = state_snapshot
        if selected_state:
            map_rows = [row for row in state_snapshot if row["state"] == selected_state]
        st.echarts_chart(
            state_map_chart_options(
                map_rows,
                METRIC_COLUMNS[metric],
                selected_state,
            ),
            height=440,
            alt=(
                f"State-level {metric.lower()} activity in "
                f"{year} Q{quarter} for "
                f"{STATE_LABELS.get(selected_state, 'India') if selected_state else 'India'}"
            ),
        )
        st.caption(
            "Geographic markers use approximate state-centre coordinates on a "
            "simplified India outline; hover over a marker for its value."
        )

with ranking_column:
    with st.container(border=True):
        st.subheader("State leaderboard")
        if selected_state:
            st.caption("Select India in Geographic scope to compare all states.")
        else:
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis"},
                    "grid": {"left": 125, "right": 24, "top": 10, "bottom": 30},
                    "xAxis": {"type": "value"},
                    "yAxis": {
                        "type": "category",
                        "inverse": True,
                        "data": [row["state_name"] for row in ranked_states],
                    },
                    "series": [
                        {
                            "type": "bar",
                            "data": [row[rank_column] for row in ranked_states],
                            "itemStyle": {
                                "color": "#5F259F",
                                "borderRadius": [0, 5, 5, 0],
                            },
                        }
                    ],
                },
                height=390,
                alt=f"Top Indian states ranked by {ranking_metric.lower()}",
            )
            visible_columns = [
                {
                    "State": row["state_name"],
                    "Transactions": row["transaction_count"],
                    "Transaction value (INR)": row["transaction_value"],
                    "Registered users": row["registered_users"],
                    "App opens": row["app_opens"],
                }
                for row in ranked_states
            ]
            st.dataframe(
                pa.Table.from_pylist(visible_columns),
                lazy=False,
                hide_index=True,
                column_config={
                    "Transaction value (INR)": st.column_config.NumberColumn(
                        format="localized"
                    ),
                },
                alt="State-level PhonePe transaction and user metrics",
            )

st.subheader("What the data shows")
if state_snapshot:
    leading_state = max(state_snapshot, key=lambda row: row[rank_column])
    state_insight = (
        f"**{leading_state['state_name']}** leads the selected quarter for "
        f"{ranking_metric.lower()}."
    )
else:
    state_insight = "State-level values are not available for this selection."

if lens == "Transactions":
    current_categories: dict[str, float] = defaultdict(float)
    for row in pulse["transactions"]:
        if row["year"] == year and row["quarter"] == quarter:
            current_categories[row["category"]] += float(row["transaction_value"])
    category_insight = (
        f"**{max(current_categories, key=current_categories.get)}** is the largest "
        "payment category by value."
        if current_categories
        else "No category breakdown is available for this quarter."
    )
else:
    current_devices: dict[str, float] = defaultdict(float)
    for row in pulse["devices"]:
        if row["year"] == year and row["quarter"] == quarter:
            current_devices[row["brand"]] += float(row["user_count"])
    category_insight = (
        f"**{max(current_devices, key=current_devices.get)}** has the largest "
        "registered-user device share."
        if current_devices
        else "No device breakdown is available for this quarter."
    )

growth_insight = (
    f"**{delta:+.1f}%** change in {metric.lower()} versus {comparison.lower()}."
    if delta is not None
    else f"Growth comparison is unavailable for {year} Q{quarter}."
)
for column, text in zip(
    st.columns(3),
    [state_insight, category_insight, growth_insight],
):
    with column:
        with st.container(border=True):
            st.markdown(text)

with st.expander("About the data and calculations"):
    st.markdown(
        """
        - Source: [PhonePe Pulse open dataset](https://github.com/PhonePe/pulse),
        published under the [CDLA-Permissive-2.0](https://github.com/PhonePe/pulse/blob/master/LICENSE).
        - The state map shows state-level values for the chosen quarter. Bubble
        positions use approximate state-centre coordinates on a simplified outline.
        - Registered users are cumulative quarter snapshots. App opens are the
        published quarterly activity measure.
        - Annual transaction trends sum available quarters; annual user trends use
        the latest available quarter in each year.
        - Payment value is not PhonePe revenue. No missing metrics are imputed.
        """
    )

csv_output = io.StringIO()
csv_fields = [
    "state",
    "state_name",
    "transaction_count",
    "transaction_value",
    "registered_users",
    "app_opens",
]
csv_writer = csv.DictWriter(csv_output, fieldnames=csv_fields)
csv_writer.writeheader()
csv_writer.writerows(state_snapshot)
pbix_path = Path(__file__).with_name("PhonePay.pbix")
with st.sidebar:
    with st.expander("Export data"):
        st.download_button(
            "Download selected-quarter state data",
            data=csv_output.getvalue().encode("utf-8"),
            file_name=f"phonepe-pulse-{year}-q{quarter}.csv",
            mime="text/csv",
            icon=":material/download:",
        )
        st.divider()
        st.caption("Power BI Desktop report")
        if pbix_path.is_file():
            st.download_button(
                "Download Power BI report",
                data=pbix_path.read_bytes(),
                file_name=pbix_path.name,
                mime="application/octet-stream",
                icon=":material/download:",
            )
        else:
            st.error(f"Power BI report file not found: {pbix_path.name}")

st.caption(
    "Data refreshes from PhonePe Pulse daily and is cached locally after download. "
    "Dataset coverage currently ends at the latest quarter published by the source."
)
