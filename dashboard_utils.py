"""Reusable formatting and dashboard helpers for the PhonePe app."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from phonepe_data import sum_metric


STATE_LABELS = {
    "andaman-and-nicobar-islands": "Andaman and Nicobar Islands",
    "andhra-pradesh": "Andhra Pradesh",
    "arunachal-pradesh": "Arunachal Pradesh",
    "assam": "Assam",
    "bihar": "Bihar",
    "chandigarh": "Chandigarh",
    "chhattisgarh": "Chhattisgarh",
    "dadra-and-nagar-haveli-and-daman-and-diu": "Dadra and Nagar Haveli and Daman and Diu",
    "delhi": "Delhi",
    "goa": "Goa",
    "gujarat": "Gujarat",
    "haryana": "Haryana",
    "himachal-pradesh": "Himachal Pradesh",
    "jammu-and-kashmir": "Jammu and Kashmir",
    "jharkhand": "Jharkhand",
    "karnataka": "Karnataka",
    "kerala": "Kerala",
    "ladakh": "Ladakh",
    "lakshadweep": "Lakshadweep",
    "madhya-pradesh": "Madhya Pradesh",
    "maharashtra": "Maharashtra",
    "manipur": "Manipur",
    "meghalaya": "Meghalaya",
    "mizoram": "Mizoram",
    "nagaland": "Nagaland",
    "odisha": "Odisha",
    "puducherry": "Puducherry",
    "punjab": "Punjab",
    "rajasthan": "Rajasthan",
    "sikkim": "Sikkim",
    "tamil-nadu": "Tamil Nadu",
    "telangana": "Telangana",
    "tripura": "Tripura",
    "uttar-pradesh": "Uttar Pradesh",
    "uttarakhand": "Uttarakhand",
    "west-bengal": "West Bengal",
}

STATE_COORDINATES = {
    "andaman-and-nicobar-islands": (11.7401, 92.6586),
    "andhra-pradesh": (15.9129, 79.74),
    "arunachal-pradesh": (28.218, 94.7278),
    "assam": (26.2006, 92.9376),
    "bihar": (25.0961, 85.3131),
    "chandigarh": (30.7333, 76.7794),
    "chhattisgarh": (21.2787, 81.8661),
    "dadra-and-nagar-haveli-and-daman-and-diu": (20.18, 73.02),
    "delhi": (28.6139, 77.209),
    "goa": (15.2993, 74.124),
    "gujarat": (22.2587, 71.1924),
    "haryana": (29.0588, 76.0856),
    "himachal-pradesh": (31.1048, 77.1734),
    "jammu-and-kashmir": (33.7782, 76.5762),
    "jharkhand": (23.6102, 85.2799),
    "karnataka": (15.3173, 75.7139),
    "kerala": (10.8505, 76.2711),
    "ladakh": (34.1526, 77.5771),
    "lakshadweep": (10.5667, 72.6417),
    "madhya-pradesh": (22.9734, 78.6569),
    "maharashtra": (19.7515, 75.7139),
    "manipur": (24.6637, 93.9063),
    "meghalaya": (25.467, 91.3662),
    "mizoram": (23.1645, 92.9376),
    "nagaland": (26.1584, 94.5624),
    "odisha": (20.9517, 85.0985),
    "puducherry": (11.9416, 79.8083),
    "punjab": (31.1471, 75.3412),
    "rajasthan": (27.0238, 74.2179),
    "sikkim": (27.533, 88.5122),
    "tamil-nadu": (11.1271, 78.6569),
    "telangana": (18.1124, 79.0193),
    "tripura": (23.9408, 91.9882),
    "uttar-pradesh": (26.8467, 80.9462),
    "uttarakhand": (30.0668, 79.0193),
    "west-bengal": (22.9868, 87.855),
}

METRIC_COLUMNS = {
    "Transaction count": "transaction_count",
    "Transaction value": "transaction_value",
    "Registered users": "registered_users",
    "App opens": "app_opens",
}


def format_count(value: float | int) -> str:
    return f"{value:,.0f}"


def format_compact_count(value: float | int) -> str:
    for scale, suffix in (
        (1_000_000_000_000, "T"),
        (1_000_000_000, "B"),
        (1_000_000, "M"),
        (1_000, "K"),
    ):
        if abs(value) >= scale:
            return f"{value / scale:,.2f}{suffix}"
    return format_count(value)


def format_inr(value: float | int) -> str:
    if value >= 1_000_000_000_000:
        return f"₹{value / 1_000_000_000_000:.2f}T"
    if value >= 1_000_000_000:
        return f"₹{value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"₹{value / 1_000_000:.2f}M"
    return f"₹{value:,.0f}"


def period_value(
    lens: str,
    metric: str,
    year: int,
    quarter: int,
    state: str | None,
    data: dict[str, list[dict[str, Any]]],
    category: str,
) -> float:
    if lens == "Transactions":
        rows = data["state_transactions"] if state else data["transactions"]
        rows = [row for row in rows if row["year"] == year and row["quarter"] == quarter]
        if state:
            rows = [row for row in rows if row["state"] == state]
        elif category != "All categories":
            rows = [row for row in rows if row["category"] == category]
    else:
        rows = data["state_users"] if state else data["users"]
        rows = [row for row in rows if row["year"] == year and row["quarter"] == quarter]
        if state:
            rows = [row for row in rows if row["state"] == state]

    return sum_metric(rows, METRIC_COLUMNS[metric])


def build_history(
    lens: str,
    metric: str,
    state: str | None,
    data: dict[str, list[dict[str, Any]]],
    category: str,
    frequency: str,
    end_year: int,
    end_quarter: int,
) -> list[dict[str, Any]]:
    if lens == "Transactions":
        rows = data["state_transactions"] if state else data["transactions"]
        if state:
            rows = [row for row in rows if row["state"] == state]
        elif category != "All categories":
            rows = [row for row in rows if row["category"] == category]
    else:
        rows = data["state_users"] if state else data["users"]
        if state:
            rows = [row for row in rows if row["state"] == state]

    column = METRIC_COLUMNS[metric]
    rows = [row for row in rows if (row["year"], row["quarter"]) <= (end_year, end_quarter)]
    grouped: dict[tuple[int, int], float] = defaultdict(float)
    for row in rows:
        grouped[(row["year"], row["quarter"])] += float(row.get(column, 0) or 0)

    if frequency == "Quarterly":
        points = sorted(grouped.items())
    elif lens == "Transactions":
        annual: dict[int, float] = defaultdict(float)
        for (year, _quarter), value in grouped.items():
            annual[year] += value
        points = [((year, 4), value) for year, value in sorted(annual.items())]
    else:
        latest_quarter: dict[int, tuple[int, float]] = {}
        for (year, quarter), value in sorted(grouped.items()):
            latest_quarter[year] = (quarter, value)
        points = [((year, quarter), value) for year, (quarter, value) in sorted(latest_quarter.items())]

    return [
        {
            "period": f"{year} Q{quarter}" if frequency == "Quarterly" else str(year),
            "year": year,
            "quarter": quarter,
            "value": value,
        }
        for (year, quarter), value in points
    ]


def state_map_chart_options(
    rows: list[dict[str, Any]], metric_column: str, selected_state: str | None
) -> dict[str, Any]:
    india_outline = [
        [68.1, 23.8], [69.5, 24.7], [70.4, 26.4], [71.8, 27.1],
        [72.6, 29.0], [73.5, 33.2], [74.7, 35.1], [77.2, 35.7],
        [79.5, 34.8], [81.9, 30.9], [84.5, 29.2], [87.0, 28.1],
        [89.7, 28.0], [92.2, 27.9], [94.4, 28.3], [96.2, 27.6],
        [95.1, 26.0], [93.9, 25.0], [92.4, 23.4], [91.8, 22.0],
        [90.2, 22.0], [88.8, 21.7], [87.5, 21.6], [86.4, 20.7],
        [85.4, 19.2], [84.1, 18.1], [82.8, 16.3], [81.4, 14.7],
        [80.2, 13.2], [79.2, 11.6], [78.6, 9.5], [77.4, 8.1],
        [76.3, 8.6], [75.5, 10.1], [74.8, 11.7], [74.0, 13.3],
        [74.0, 15.0], [73.4, 16.8], [72.7, 18.3], [72.1, 20.0],
        [70.9, 20.7], [70.2, 22.0], [69.0, 22.7], [68.1, 23.8],
    ]
    values = [
        float(row.get(metric_column, 0) or 0)
        for row in rows
        if float(row.get(metric_column, 0) or 0) > 0
    ]
    minimum = min(values, default=0)
    maximum = max(values, default=1)
    if minimum == maximum:
        maximum += 1

    state_points = []
    for row in rows:
        state = row["state"]
        coordinates = STATE_COORDINATES.get(state)
        value = float(row.get(metric_column, 0) or 0)
        if not coordinates or value <= 0:
            continue
        latitude, longitude = coordinates
        state_points.append(
            {
                "name": STATE_LABELS.get(state, state.replace("-", " ").title()),
                "value": [longitude, latitude, value],
                "itemStyle": {
                    "color": "#D946EF" if state == selected_state else "#5F259F",
                    "borderColor": "#FFFFFF",
                    "borderWidth": 1.5,
                },
            }
        )

    return {
        "tooltip": {
            "trigger": "item",
            "confine": True,
            "formatter": "{b}<br/>{c}",
        },
        "grid": {"left": 12, "right": 12, "top": 12, "bottom": 12},
        "xAxis": {
            "type": "value",
            "min": 67,
            "max": 98.5,
            "show": False,
            "splitLine": {"show": False},
        },
        "yAxis": {
            "type": "value",
            "min": 6,
            "max": 38.5,
            "show": False,
            "splitLine": {"show": False},
        },
        "visualMap": {
            "show": False,
            "type": "continuous",
            "seriesIndex": 1,
            "dimension": 2,
            "min": minimum,
            "max": maximum,
            "inRange": {"symbolSize": [8, 28]},
        },
        "series": [
            {
                "name": "India outline",
                "type": "line",
                "data": india_outline,
                "symbol": "none",
                "silent": True,
                "lineStyle": {"color": "#8A6BAA", "width": 2},
            },
            {
                "name": metric_column.replace("_", " ").title(),
                "type": "scatter",
                "data": state_points,
                "encode": {"x": 0, "y": 1, "tooltip": [2]},
                "emphasis": {"focus": "self", "scale": 1.25},
            },
        ],
    }
