"""Shared report-aligned filters, summaries, and chart helpers."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from typing import Any

import pyarrow as pa
import streamlit as st

from dashboard_utils import (
    STATE_LABELS,
    format_compact_count,
    format_inr,
    state_map_chart_options,
)
from powerbi_data import deduplicate_user_rows


def report_data() -> dict[str, list[dict[str, Any]]]:
    return st.session_state["powerbi_data"]


def period_filters(
    data: dict[str, list[dict[str, Any]]],
    dataset: str,
    page_key: str,
) -> tuple[int, int, str | None]:
    rows = data[dataset]
    years = sorted({row["year"] for row in rows}, reverse=True)
    if not years:
        st.error(f"The Power BI {dataset.replace('_', ' ')} table has no data.")
        st.stop()

    st.sidebar.markdown("**Report filters**")
    year = st.sidebar.selectbox(
        "Year",
        years,
        key=f"{page_key}_year",
    )
    quarters = sorted(
        {row["quarter"] for row in rows if row["year"] == year},
    )
    quarter = st.sidebar.selectbox(
        "Quarter",
        quarters,
        index=len(quarters) - 1,
        format_func=lambda value: f"Q{value}",
        key=f"{page_key}_quarter",
    )

    states = sorted({row["state"] for row in rows})
    state_labels = ["All India"] + [
        STATE_LABELS.get(state, state.replace("-", " ").title())
        for state in states
    ]
    state_by_label = dict(zip(state_labels[1:], states))
    state_label = st.sidebar.selectbox(
        "State",
        state_labels,
        key=f"{page_key}_state",
    )
    selected_state = state_by_label.get(state_label)
    return year, quarter, selected_state


def rows_for_period(
    rows: list[dict[str, Any]],
    year: int,
    quarter: int,
    state: str | None,
) -> list[dict[str, Any]]:
    return [
        row
        for row in rows
        if row["year"] == year
        and row["quarter"] == quarter
        and (state is None or row["state"] == state)
    ]


def aggregate_by(
    rows: list[dict[str, Any]],
    group_column: str,
    value_column: str,
) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for row in rows:
        totals[str(row[group_column])] += float(row.get(value_column, 0) or 0)
    return dict(totals)


def state_summary(
    rows: list[dict[str, Any]],
    value_columns: tuple[str, ...],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, float]] = {}
    for row in rows:
        state = row["state"]
        summary = grouped.setdefault(
            state,
            {column: 0.0 for column in value_columns},
        )
        for column in value_columns:
            summary[column] += float(row.get(column, 0) or 0)

    return [
        {
            "state": state,
            "State": STATE_LABELS.get(state, state.replace("-", " ").title()),
            **summary,
        }
        for state, summary in grouped.items()
    ]


def user_state_summary(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return state_summary(
        deduplicate_user_rows(rows),
        ("registered_users", "app_opens"),
    )


def historical_totals(
    rows: list[dict[str, Any]],
    value_columns: tuple[str, ...],
    state: str | None,
    *,
    deduplicate_users: bool = False,
) -> tuple[list[str], dict[str, list[float]]]:
    if state is not None:
        rows = [row for row in rows if row["state"] == state]
    if deduplicate_users:
        rows = deduplicate_user_rows(rows)

    grouped: dict[tuple[int, int], dict[str, float]] = {}
    for row in rows:
        period = (row["year"], row["quarter"])
        totals = grouped.setdefault(
            period,
            {column: 0.0 for column in value_columns},
        )
        for column in value_columns:
            totals[column] += float(row.get(column, 0) or 0)

    periods = sorted(grouped)
    labels = [f"{year} Q{quarter}" for year, quarter in periods]
    series = {
        column: [grouped[period][column] for period in periods]
        for column in value_columns
    }
    return labels, series


def metric_row(metrics: list[tuple[str, str]]) -> None:
    with st.container(horizontal=True):
        for label, value in metrics:
            st.metric(label, value, border=True)


def render_bar_chart(
    title: str,
    values: dict[str, float],
    *,
    alt: str,
    horizontal: bool = False,
    limit: int = 12,
) -> None:
    st.subheader(title)
    top_values = sorted(values.items(), key=lambda item: item[1], reverse=True)[:limit]
    if not top_values:
        st.info("No values are available for this selection.")
        return

    if horizontal:
        x_axis = {"type": "value"}
        y_axis = {
            "type": "category",
            "inverse": True,
            "data": [label for label, _ in reversed(top_values)],
        }
        chart_values = [value for _, value in reversed(top_values)]
    else:
        x_axis = {
            "type": "category",
            "data": [label for label, _ in top_values],
            "axisLabel": {"rotate": 30, "interval": 0},
        }
        y_axis = {"type": "value"}
        chart_values = [value for _, value in top_values]

    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": {"left": 35, "right": 20, "top": 18, "bottom": 65},
            "xAxis": x_axis,
            "yAxis": y_axis,
            "series": [
                {
                    "type": "bar",
                    "data": chart_values,
                    "itemStyle": {"color": "#5F259F"},
                }
            ],
        },
        height=max(300, min(520, 80 + len(chart_values) * 28)),
        alt=alt,
    )


def render_pie_chart(
    title: str,
    values: dict[str, float],
    *,
    alt: str,
) -> None:
    st.subheader(title)
    chart_values = [
        {"name": label, "value": value}
        for label, value in sorted(values.items(), key=lambda item: item[1], reverse=True)
        if value > 0
    ]
    if not chart_values:
        st.info("No values are available for this selection.")
        return

    st.echarts_chart(
        {
            "tooltip": {"trigger": "item", "valueFormatter": "compact"},
            "series": [
                {
                    "type": "pie",
                    "radius": ["38%", "72%"],
                    "data": chart_values,
                    "label": {"formatter": "{b}: {d}%"},
                }
            ],
        },
        height=330,
        alt=alt,
    )


def render_trend_chart(
    title: str,
    labels: list[str],
    series: dict[str, list[float]],
    *,
    alt: str,
) -> None:
    st.subheader(title)
    if not labels:
        st.info("No historical values are available for this selection.")
        return

    chart_series = [
        {
            "name": label.replace("_", " ").title(),
            "type": "line",
            "smooth": True,
            "showSymbol": False,
            "data": values,
        }
        for label, values in series.items()
    ]
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "legend": {},
            "grid": {"left": 65, "right": 24, "top": 38, "bottom": 60},
            "xAxis": {
                "type": "category",
                "data": labels,
                "axisLabel": {"rotate": 35},
            },
            "yAxis": {"type": "value"},
            "series": chart_series,
        },
        height=350,
        alt=alt,
    )


def render_state_map(
    rows: list[dict[str, Any]],
    metric: str,
    state: str | None,
    *,
    alt: str,
) -> None:
    st.subheader("State map")
    if not rows:
        st.info("No state data is available for this selection.")
        return
    st.echarts_chart(
        state_map_chart_options(rows, metric, state),
        height=400,
        alt=alt,
    )


def state_map_rows(
    summary: list[dict[str, Any]],
    metric: str,
) -> list[dict[str, Any]]:
    return [
        {"state": row["state"], metric: row.get(metric, 0)}
        for row in summary
    ]


def render_state_table(
    summary: list[dict[str, Any]],
    columns: dict[str, str],
    *,
    alt: str,
) -> None:
    rows = [
        {
            "State": row["State"],
            **{
                label: (
                    format_inr(row[column])
                    if "amount" in column
                    else format_compact_count(row[column])
                )
                for label, column in columns.items()
            },
        }
        for row in sorted(
            summary,
            key=lambda row: float(
                row.get(next(iter(columns.values())), 0) or 0
            ),
            reverse=True,
        )
    ]
    if rows:
        st.dataframe(
            pa.Table.from_pylist(rows),
            lazy=False,
            hide_index=True,
            alt=alt,
        )
    else:
        st.info("No state data is available for this selection.")


def district_labels(
    rows: list[dict[str, Any]],
    label_column: str,
    value_column: str,
) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for row in rows:
        state = STATE_LABELS.get(
            row["state"],
            row["state"].replace("-", " ").title(),
        )
        label = f"{row[label_column]} · {state}"
        totals[label] += float(row.get(value_column, 0) or 0)
    return dict(totals)


def display_period(year: int, quarter: int) -> str:
    return f"{year} · Q{quarter}"


def state_display_name(state: str | None) -> str:
    if state is None:
        return "India"
    return STATE_LABELS.get(state, state.replace("-", " ").title())


def render_csv_download(
    rows: list[dict[str, Any]],
    *,
    file_name: str,
    key: str,
) -> None:
    if not rows:
        return

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    with st.sidebar.expander("Export data"):
        st.download_button(
            "Download selected-quarter state data",
            data=output.getvalue().encode("utf-8"),
            file_name=file_name,
            mime="text/csv",
            key=key,
            icon=":material/download:",
        )

