import streamlit as st

from report_dashboard import (
    aggregate_by,
    display_period,
    historical_totals,
    metric_row,
    period_filters,
    report_data,
    render_pie_chart,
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
year, quarter, state = period_filters(data, "transactions", "transaction_overview")
rows = rows_for_period(data["transactions"], year, quarter, state)
state_label = state_display_name(state)

st.title("Decoding transaction dynamics on PhonePe")
st.caption(f"Power BI report page · {display_period(year, quarter)} · {state_label}")
if not rows:
    st.info("No transaction records are available for this report selection.")
else:
    amount = sum(row["transaction_amount"] for row in rows)
    count = sum(row["transaction_count"] for row in rows)
    metric_row(
        [
            ("Transaction amount", f"₹{amount:,.0f}"),
            ("Transaction count", f"{count:,.0f}"),
            ("Payment categories", f"{len({row['transaction_name'] for row in rows})}"),
        ]
    )

    chart_columns = st.columns(2, gap="large")
    with chart_columns[0]:
        render_pie_chart(
            "Transaction amount by category",
            aggregate_by(rows, "transaction_name", "transaction_amount"),
            alt="PhonePe transaction amount split across payment categories",
        )
    with chart_columns[1]:
        render_pie_chart(
            "Transaction count by category",
            aggregate_by(rows, "transaction_name", "transaction_count"),
            alt="PhonePe transaction counts split across payment categories",
        )

    labels, series = historical_totals(
        data["transactions"],
        ("transaction_amount",),
        state,
    )
    render_trend_chart(
        "Transaction amount over time",
        labels,
        series,
        alt=f"PhonePe transaction amount trend for {state_label}",
    )

    summary = state_summary(rows, ("transaction_amount", "transaction_count"))
    map_column, table_column = st.columns([1, 1.25], gap="large")
    with map_column:
        render_state_map(
            state_map_rows(summary, "transaction_amount"),
            "transaction_amount",
            state,
            alt=f"Transaction amount across Indian states for {display_period(year, quarter)}",
        )
    with table_column:
        st.subheader("State transaction summary")
        render_state_table(
            summary,
            {
                "Transaction amount": "transaction_amount",
                "Transaction count": "transaction_count",
            },
            alt="PhonePe transaction amount and count by state",
        )
    export_summary = state_summary(
        rows_for_period(data["transactions"], year, quarter, None),
        ("transaction_amount", "transaction_count"),
    )
    render_csv_download(
        export_summary,
        file_name=f"phonepe-transactions-{year}-q{quarter}.csv",
        key="export_transactions",
    )
