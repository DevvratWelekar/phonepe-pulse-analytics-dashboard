import streamlit as st

from powerbi_data import deduplicate_user_rows
from report_dashboard import (
    aggregate_by,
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
    user_state_summary,
)


data = report_data()
year, quarter, state = period_filters(data, "users", "user_devices")
period_rows = rows_for_period(data["users"], year, quarter, state)
unique_rows = deduplicate_user_rows(period_rows)
state_label = state_display_name(state)

st.title("Device dominance and user engagement")
st.caption(f"Power BI report page · {display_period(year, quarter)} · {state_label}")
st.caption(
    "The model repeats user totals on device rows; registered users and app opens "
    "are counted once per state and period."
)
if not unique_rows:
    st.info("No aggregated user records are available for this report selection.")
else:
    metric_row(
        [
            (
                "Registered users",
                f"{sum(row['registered_users'] for row in unique_rows):,.0f}",
            ),
            ("App opens", f"{sum(row['app_opens'] for row in unique_rows):,.0f}"),
            ("Device brands", f"{len({row['brand'] for row in period_rows})}"),
        ]
    )
    columns = st.columns(2, gap="large")
    with columns[0]:
        render_bar_chart(
            "Users by device brand",
            aggregate_by(period_rows, "brand", "count"),
            alt="Registered PhonePe devices by brand",
        )
    with columns[1]:
        summary = user_state_summary(unique_rows)
        render_state_map(
            state_map_rows(summary, "registered_users"),
            "registered_users",
            state,
            alt=f"Registered PhonePe users across Indian states for {display_period(year, quarter)}",
        )

    labels, series = historical_totals(
        data["users"],
        ("registered_users", "app_opens"),
        state,
        deduplicate_users=True,
    )
    trend_columns = st.columns(2, gap="large")
    with trend_columns[0]:
        render_trend_chart(
            "Registered users over time",
            labels,
            {"registered_users": series["registered_users"]},
            alt=f"Registered PhonePe users over time for {state_label}",
        )
    with trend_columns[1]:
        render_trend_chart(
            "App opens over time",
            labels,
            {"app_opens": series["app_opens"]},
            alt=f"PhonePe app opens over time for {state_label}",
        )
    st.subheader("State user summary")
    render_state_table(
        user_state_summary(unique_rows),
        {
            "Registered users": "registered_users",
            "App opens": "app_opens",
        },
        alt="PhonePe registered users and app opens by state",
    )
    export_summary = user_state_summary(
        rows_for_period(data["users"], year, quarter, None)
    )
    render_csv_download(
        export_summary,
        file_name=f"phonepe-users-{year}-q{quarter}.csv",
        key="export_users",
    )

if period_rows and any(row["app_opens"] == 0 for row in unique_rows):
    st.caption(
        "The Power BI model contains zero app-open values for some periods; "
        "they are displayed as reported, not estimated."
    )
