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
    "district_users",
    "user_engagement",
)
rows = rows_for_period(data["district_users"], year, quarter, state)
state_label = state_display_name(state)

st.title("User engagement and growth strategy")
st.caption(f"Power BI report page · {display_period(year, quarter)} · {state_label}")
if not rows:
    st.info("No district user records are available for this selection.")
else:
    metric_row(
        [
            (
                "Registered users",
                f"{sum(row['registered_users'] for row in rows):,.0f}",
            ),
            ("App opens", f"{sum(row['app_opens'] for row in rows):,.0f}"),
            ("Districts with data", f"{len({row['district'] for row in rows})}"),
        ]
    )

    labels, series = historical_totals(
        data["district_users"],
        ("registered_users", "app_opens"),
        state,
    )
    trend_columns = st.columns(2, gap="large")
    with trend_columns[0]:
        render_trend_chart(
            "Registered users over time",
            labels,
            {"registered_users": series["registered_users"]},
            alt=f"District registered users over time for {state_label}",
        )
    with trend_columns[1]:
        render_trend_chart(
            "App opens over time",
            labels,
            {"app_opens": series["app_opens"]},
            alt=f"District app opens over time for {state_label}",
        )

    summary = state_summary(rows, ("registered_users", "app_opens"))
    charts = st.columns(2, gap="large")
    with charts[0]:
        render_bar_chart(
            "App opens by state",
            {row["State"]: row["app_opens"] for row in summary},
            alt=f"App opens by state for {display_period(year, quarter)}",
        )
    with charts[1]:
        render_bar_chart(
            "Top districts by app opens",
            district_labels(rows, "district", "app_opens"),
            horizontal=True,
            alt=f"Districts with the highest app opens for {display_period(year, quarter)}",
        )

    map_column, table_column = st.columns([1, 1.25], gap="large")
    with map_column:
        render_state_map(
            state_map_rows(summary, "app_opens"),
            "app_opens",
            state,
            alt=f"App opens across Indian states for {display_period(year, quarter)}",
        )
    with table_column:
        st.subheader("State user summary")
        render_state_table(
            summary,
            {
                "Registered users": "registered_users",
                "App opens": "app_opens",
            },
            alt="District-model registered users and app opens by state",
        )
    export_summary = state_summary(
        rows_for_period(data["district_users"], year, quarter, None),
        ("registered_users", "app_opens"),
    )
    render_csv_download(
        export_summary,
        file_name=f"phonepe-user-engagement-{year}-q{quarter}.csv",
        key="export_user_engagement",
    )
