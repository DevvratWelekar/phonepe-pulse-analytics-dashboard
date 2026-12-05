# PhonePe Pulse Analytics Dashboard

An interactive Streamlit dashboard for exploring PhonePe transaction, user,
state, category, and device data across India.

## Features

- National and state-level transaction analysis
- Registered user and app activity analysis
- Quarterly and annual trends
- Growth comparisons
- State bubble map and leaderboard
- CSV data export
- Downloadable Power BI report

## Requirements

- Windows
- Python 3.10 or newer
- Internet connection

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit, usually `http://localhost:8501`.

## Project Files

```text
app.py                 Streamlit dashboard
dashboard_utils.py     Charts and formatting helpers
phonepe_data.py        Data loading and parsing
PhonePay.pbix          Power BI report
requirements.txt       Python dependencies
tests/                 Unit tests
data/cache/            Downloaded data cache
```

## Data Source

Data is downloaded from the
[PhonePe Pulse GitHub repository](https://github.com/PhonePe/pulse).
It is cached locally for 24 hours.

Data is licensed under the
[Community Data License Agreement – Permissive – Version 2.0](https://github.com/PhonePe/pulse/blob/master/LICENSE).

## Tests

```powershell
python -m unittest discover -s tests
```

## Author

- **Name:** Devvrat Welekar
- **Email:** [devwelekar@gmail.com](mailto:devwelekar@gmail.com)
