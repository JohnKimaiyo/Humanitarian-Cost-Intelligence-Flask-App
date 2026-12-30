# HCIP: Humanitarian Cost Intelligence Platform

A Flask dashboard that turns raw programme data into cost analysis and machine learning insights. Upload a CSV or Excel file and the charts build automatically.

## Features

- **Forgiving data cleaning:** recognises common column name variations, removes exact duplicates and reports questionable values
- **Statistical analysis:** KPI cards, group comparisons, spending share, yearly trends, cost per outcome, budget utilisation and distributions
- **Machine learning:** key drivers (random forest), clusters (K-means), unusual records (isolation forest) and straight-line forecasts
- **Filters** that apply to the whole dashboard
- **Export** of each analysis to Excel or PDF

## Tech stack

Python, Flask, pandas, scikit-learn, Chart.js, openpyxl and ReportLab.

## Getting started

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and upload your data.

## Data format

These columns unlock all the analyses. Other numeric and category columns also work.

| Column | Example |
| --- | --- |
| Programme_ID | P001 |
| Country | Kenya |
| Donor | Donor A |
| Year | 2024 |
| Intervention | Health |
| Approved_Budget_USD | 50000 |
| Actual_Expenditure_USD | 46500 |
| Actual_Participants | 1200 |
| Successful_Outcomes | 950 |

Forecasts need at least 3 years of data, and prediction needs at least 20 rows.

## Project structure

```
├── app.py
├── config.py
├── requirements.txt
├── services/
│   ├── __init__.py
│   ├── analysis.py
│   ├── cleaning.py
│   ├── export.py
│   └── intent.py
└── templates/
    └── index.html
```

## Limitations

- One shared dataset at a time, with no user accounts
- Machine learning results are indicative. They show association, not cause.
- Do not expose the app publicly without password protection
- Never commit real programme data to this repository
