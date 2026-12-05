import streamlit as st

from report_dashboard import (
    display_period,
    district_labels,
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
year, quarter, state = period_filters(
    data,
    "district_transactions",
    "transaction_expansion",
)
rows = rows_for_period(data["district_transactions"], year, quarter, state)
state_label = state_display_name(state)

st.title("Transaction analysis for market expansion")
st.caption(f"Power BI report page · {display_period(year, quarter)} · {state_label}")
if not rows:
    st.info("No district transaction records are available for this selection.")
else:
    metric_row(
        [
            (
                "Transaction amount",
                f"₹{sum(row['transaction_amount'] for row in rows):,.0f}",
            ),
            (
                "Transaction count",
                f"{sum(row['transaction_count'] for row in rows):,.0f}",
            ),
            ("Districts with data", f"{len({row['name'] for row in rows})}"),
        ]
    )

    labels, series = historical_totals(
        data["district_transactions"],
        ("transaction_count", "transaction_amount"),
        state,
    )
    trend_columns = st.columns(2, gap="large")
    with trend_columns[0]:
        render_trend_chart(
            "Transaction count over time",
            labels,
            {"transaction_count": series["transaction_count"]},
            alt=f"District transaction counts over time for {state_label}",
        )
    with trend_columns[1]:
        render_trend_chart(
            "Transaction amount over time",
            labels,
            {"transaction_amount": series["transaction_amount"]},
            alt=f"District transaction amounts over time for {state_label}",
        )

    summary = state_summary(rows, ("transaction_count", "transaction_amount"))
    charts = st.columns(2, gap="large")
    with charts[0]:
        render_bar_chart(
            "Transaction count by state",
            {row["State"]: row["transaction_count"] for row in summary},
            alt=f"District transaction counts by state for {display_period(year, quarter)}",
        )
    with charts[1]:
        render_bar_chart(
            "Top districts by transaction count",
            district_labels(rows, "name", "transaction_count"),
            horizontal=True,
            alt=f"Districts with the highest transaction counts for {display_period(year, quarter)}",
        )

    map_column, table_column = st.columns([1, 1.25], gap="large")
    with map_column:
        render_state_map(
            state_map_rows(summary, "transaction_count"),
            "transaction_count",
            state,
            alt=f"District transaction counts across Indian states for {display_period(year, quarter)}",
        )
    with table_column:
        st.subheader("State transaction summary")
        render_state_table(
            summary,
            {
                "Transaction count": "transaction_count",
                "Transaction amount": "transaction_amount",
            },
            alt="Transaction counts and amounts by state from the Power BI district model",
        )
    export_summary = state_summary(
        rows_for_period(data["district_transactions"], year, quarter, None),
        ("transaction_count", "transaction_amount"),
    )
    render_csv_download(
        export_summary,
        file_name=f"phonepe-transaction-districts-{year}-q{quarter}.csv",
        key="export_transaction_expansion",
    )
