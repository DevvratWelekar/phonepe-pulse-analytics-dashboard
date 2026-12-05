import streamlit as st

from report_dashboard import (
    display_period,
    historical_totals,
    metric_row,
    period_filters,
    report_data,
    render_bar_chart,
    render_csv_download,
    render_state_map,
    render_state_table,
    render_trend_chart,
    rows_for_period,
    state_display_name,
    state_map_rows,
    state_summary,
)


data = report_data()
year, quarter, state = period_filters(data, "insurance", "insurance")
rows = rows_for_period(data["insurance"], year, quarter, state)
state_label = state_display_name(state)

st.title("Insurance penetration and growth potential")
st.caption(f"Power BI report page · {display_period(year, quarter)} · {state_label}")
if not rows:
    st.info("No insurance records are available for this report selection.")
else:
    metric_row(
        [
            (
                "Insurance amount",
                f"₹{sum(row['insurance_amount'] for row in rows):,.0f}",
            ),
            (
                "Insurance count",
                f"{sum(row['insurance_count'] for row in rows):,.0f}",
            ),
            ("States with data", f"{len({row['state'] for row in rows})}"),
        ]
    )

    labels, series = historical_totals(
        data["insurance"],
        ("insurance_amount", "insurance_count"),
        state,
    )
    trend_columns = st.columns(2, gap="large")
    with trend_columns[0]:
        render_trend_chart(
            "Insurance amount over time",
            labels,
            {"insurance_amount": series["insurance_amount"]},
            alt=f"Insurance amount over time for {state_label}",
        )
    with trend_columns[1]:
        render_trend_chart(
            "Insurance count over time",
            labels,
            {"insurance_count": series["insurance_count"]},
            alt=f"Insurance count over time for {state_label}",
        )

    summary = state_summary(rows, ("insurance_amount", "insurance_count"))
    charts = st.columns(2, gap="large")
    with charts[0]:
        render_bar_chart(
            "Insurance amount by state",
            {
                row["State"]: row["insurance_amount"]
                for row in summary
            },
            alt=f"Insurance amount by state for {display_period(year, quarter)}",
        )
    with charts[1]:
        render_bar_chart(
            "Insurance count by state",
            {
                row["State"]: row["insurance_count"]
                for row in summary
            },
            alt=f"Insurance counts by state for {display_period(year, quarter)}",
        )

    map_column, table_column = st.columns([1, 1.25], gap="large")
    with map_column:
        render_state_map(
            state_map_rows(summary, "insurance_amount"),
            "insurance_amount",
            state,
            alt=f"Insurance amount across Indian states for {display_period(year, quarter)}",
        )
    with table_column:
        st.subheader("State insurance summary")
        render_state_table(
            summary,
            {
                "Insurance amount": "insurance_amount",
                "Insurance count": "insurance_count",
            },
            alt="Insurance amount and policy counts by state",
        )
    export_summary = state_summary(
        rows_for_period(data["insurance"], year, quarter, None),
        ("insurance_amount", "insurance_count"),
    )
    render_csv_download(
        export_summary,
        file_name=f"phonepe-insurance-{year}-q{quarter}.csv",
        key="export_insurance",
    )
