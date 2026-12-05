# PhonePe Pulse Analytics Dashboard

An interactive Streamlit dashboard for exploring India's digital payment and
user activity through the public PhonePe Pulse dataset. It combines national,
state, category, and device-level views with growth metrics, trends, rankings,
and downloadable reports.

[![Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/Data-CDLA--Permissive--2.0-blue)](https://github.com/PhonePe/pulse/blob/master/LICENSE)

## Overview

Use the dashboard to compare PhonePe transaction activity and registered-user
growth across India from 2018 onward. Filters update the KPIs, charts, state
bubble map, and leaderboard in real time.

The application uses no database and requires no API credentials. Public JSON
data is downloaded from the PhonePe Pulse repository and cached locally for
24 hours.

## Features

- **Transaction and user views**: switch between payment activity and user
  registrations/app opens.
- **Geographic analysis**: view national totals or focus on an individual state.
- **Quarter and year filters**: explore the selected quarter or compare trends
  over time.
- **KPI indicators**: show the current period value and year-over-year or
  previous-quarter growth.
- **Payment breakdowns**: compare transaction categories or device brands.
- **Trend charts**: switch between quarterly and annual aggregation.
- **State map**: inspect state-level activity on a simplified India outline.
- **State leaderboard**: rank states by transaction count, transaction value,
  registered users, or app opens.
- **Data exports**: download selected-quarter state data as CSV or open the
  included Power BI report.

## Quick start

### Prerequisites

- Windows PowerShell
- Python 3.10 or newer
- Internet access for initial data download and cache refreshes
- Power BI Desktop if you want to open `PhonePay.pbix`

### Installation

```powershell
git clone https://github.com/DevvratWelekar/phonepe-pulse-analytics-dashboard.git
cd phonepe-pulse-analytics-dashboard

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Run the dashboard

```powershell
streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`.

## Using the dashboard

Use the sidebar to configure:

| Control | Options |
|---|---|
| Data view | Transactions or Users |
| Year and quarter | Available source periods |
| Geographic scope | India or a selected state |
| Primary measure | Transaction count, transaction value, registered users, or app opens |
| Category/brand | Payment category or device brand |
| Trend interval | Quarterly or annual |
| Growth comparison | Year over year or previous quarter |
| Ranking metric | Transaction or user metric |
| State leaderboard size | 5, 10, 15, or 20 states |

The main page is organized into:

1. **Performance overview**: period KPIs and growth.
2. **Trends and activity**: time-series and category/device charts.
3. **Geographic activity**: state bubble map and leaderboard.
4. **What the data shows**: dynamic observations for the selected view.

## Power BI report

Open **Export data** in the sidebar and select **Download Power BI report** to
download `PhonePay.pbix`. Open the file in Microsoft Power BI Desktop.

The sidebar also provides a CSV download containing state-level data for the
selected year and quarter.

## Project structure

```text
.
├── app.py                 # Streamlit application and dashboard layout
├── dashboard_utils.py     # Chart options, formatting, and aggregation helpers
├── phonepe_data.py        # PhonePe JSON download, parsing, and cache logic
├── requirements.txt       # Python dependencies
├── PhonePay.pbix          # Included Power BI report
├── data/
│   └── cache/             # Local downloaded JSON cache
└── tests/
    └── test_phonepe_data.py
```

## Data and definitions

Source: [PhonePe Pulse](https://github.com/PhonePe/pulse).

- **Transaction count**: number of transactions represented in the source
  aggregate.
- **Transaction value**: total payment value represented in the source data.
  This is not PhonePe company revenue.
- **Registered users**: a quarter snapshot, not a unique count across all
  periods.
- **App opens**: app activity count reported for the period.
- **Growth**: percentage change against the previous quarter or the same quarter
  in the previous year.

State map coordinates are approximate state centres. State bubble values include
all categories for the selected quarter; category filtering applies to national
category breakdowns. Device-brand breakdowns are not published for every
quarter.

## Data caching

Downloaded JSON files are stored under `data/cache/` and refreshed after
24 hours. Cache files can be deleted to force a full refresh:

```powershell
Remove-Item -Recurse -Force .\data\cache
```

An internet connection is required when cached data is missing or expired.

## Tests

Run the unit test suite from the project root:

```powershell
python -m unittest discover -s tests
```

The tests cover source-data parsers, state-name normalization, growth
calculations, dashboard formatters, trend data, and state map structure.

## Troubleshooting

| Problem | Resolution |
|---|---|
| Streamlit cannot start | Activate the virtual environment and reinstall `requirements.txt`. |
| Data loading fails | Check your internet connection and verify access to GitHub. |
| Missing or stale cache data | Delete `data/cache/` and restart the dashboard. |
| Power BI report is unavailable | Confirm that `PhonePay.pbix` exists in the project root. |
| A source period is missing | The dashboard only shows periods available from the public PhonePe Pulse repository. |

## License

The application source is provided for analytics and visualization purposes.
PhonePe Pulse data is licensed under the
[Community Data License Agreement – Permissive – Version 2.0](https://github.com/PhonePe/pulse/blob/master/LICENSE).
