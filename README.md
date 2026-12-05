# PhonePe Pulse Analytics Dashboard

An interactive Streamlit dashboard that follows the five analysis pages in
`PhonePay.pbix` and reads the data exported from its Power BI model.

## Report pages

- Transaction overview: payment category split, state summary, and trends
- User and device analysis: device-brand counts, users, and app opens
- Insurance analysis: state-level policy counts and amounts
- Transaction market expansion: state and district transaction activity
- User engagement and growth: state and district registrations and app opens
- Selected-quarter state summaries can be downloaded as CSV

## Requirements

- Windows
- Python 3.10 or newer
- Power BI Desktop, to refresh the model data export

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit, usually `http://localhost:8501`.

## Refresh Power BI data

Open `PhonePay.pbix` in Power BI Desktop and wait for the report to finish
loading. From the project root, run:

```powershell
.\scripts\export_powerbi_data.ps1
```

The script exports the five report model tables to `data/powerbi/`. Streamlit
uses these local CSV snapshots directly and does not substitute data from the
online PhonePe Pulse repository. Re-run the export after refreshing or changing
the Power BI model.

## Project Files

```text
PhonePe-Pulse-Dashboard/
├── .streamlit/
│   └── config.toml
├── data/
│   └── powerbi/
│       ├── aggreated_transaction.csv
│       ├── aggreated_user.csv
│       ├── aggreated_insurance.csv
│       ├── map_transaction.csv
│       └── map_user.csv
├── scripts/
│   └── export_powerbi_data.ps1
├── app_pages/
│   ├── transactions.py
│   ├── users.py
│   ├── insurance.py
│   ├── market_expansion.py
│   └── user_engagement.py
├── powerbi_data.py
├── report_dashboard.py
├── tests/
│   ├── test_phonepe_data.py
│   └── test_powerbi_data.py
├── app.py
├── dashboard_utils.py
├── phonepe_data.py
├── PhonePay.pbix
├── README.md
└── requirements.txt
```

## Data Source

The dashboard uses the model tables embedded in `PhonePay.pbix`, exported
locally by the Power BI Desktop script. The report's underlying dataset is
PhonePe Pulse:
[PhonePe Pulse GitHub repository](https://github.com/PhonePe/pulse).

Data is licensed under the
[Community Data License Agreement – Permissive – Version 2.0](https://github.com/PhonePe/pulse/blob/master/LICENSE).

## Tests

```powershell
python -m unittest discover -s tests
```

## Author

- **Name:** Devvrat Welekar
- **Email:** [devwelekar@gmail.com](mailto:devwelekar@gmail.com)
