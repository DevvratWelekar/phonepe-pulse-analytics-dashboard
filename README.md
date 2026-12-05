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
PhonePe-Pulse-Dashboard/
├── .streamlit/
│   └── config.toml
├── data/
│   └── cache/
│       └── data/
│           ├── aggregated/
│           │   ├── transaction/country/india/
│           │   └── user/country/india/
│           └── map/
│               ├── transaction/hover/country/india/
│               └── user/hover/country/india/
├── tests/
│   └── test_phonepe_data.py
├── app.py
├── dashboard_utils.py
├── phonepe_data.py
├── PhonePay.pbix
├── README.md
└── requirements.txt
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
