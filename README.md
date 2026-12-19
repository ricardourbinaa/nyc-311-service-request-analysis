# NYC 311 Service Request Analysis

A Streamlit dashboard for exploring 2025 NYC 311 service requests stored in PostgreSQL. The project looks at borough-level request volume, agency workload, recorded closures, and elapsed time to close.

## Dashboard

- **Overview:** total requests, requests marked closed, closure rate, agency count, monthly volume, and common complaint types.
- **Geographic Analysis:** borough comparisons and a coordinate map for all geocoded requests or requests closed near the 60-day mark.
- **Agency Performance:** request volume and recorded closure rates for the busiest agencies.
- **Resolution Intelligence:** resolution-time distribution and the exploratory near-60-day pattern.

The dashboard uses the existing `service_requests` table. It does not create or modify database objects.

![NYC 311 dashboard overview](screenshots/dashboard1.png)
## Data and interpretation

The local 2025 dataset contains 3,655,441 records. Raw CSVs and database files are not included in this repository. Provide your own authorized NYC 311 extract if you want to recreate the local database.

- Closure rate is the share of records with `status = 'Closed'`; it is not adjusted for case mix or a measure of service quality.
- Resolution time is `closed_date - created_date` for closed requests with valid, non-negative durations.
- “Near 60 days” means a recorded closure within one hour of 1,440 elapsed hours. The timestamp pattern does not explain why those requests closed then.
- The map uses records with coordinates inside the NYC map extent. The all-request view groups locations into roughly 1 km cells; the near-60-day view uses finer cells and shows the busiest locations. Borough request counts are not population-adjusted.

![NYC 311 dashboard geographic](screenshots/dashboard2.png)

## Run locally

The app expects PostgreSQL on `localhost:5432`, database `nyc_311_analytics`, user `postgres`, and a populated `service_requests` table.

From the project root in PowerShell, install the packages:

```powershell
python -m pip install -r requirement.txt
```

Copy `.env.example` to `.env` in the project root, then replace the placeholder with your local PostgreSQL password:

```text
NYC_311_DB_PASSWORD=your-local-password
```

Then launch the app:

```powershell
python -m streamlit run app/dashboard.py
```

The local `.env` password file is ignored by Git. Commit `.env.example`, not `.env`, and never share the real password.

![NYC 311 Dashboard](screenshots/dashboard3.png)

## Recreate the database

For a fresh local setup, create an empty PostgreSQL database, apply `sql/schema.sql`, and place the four source CSVs in `data/raw/` with the filenames expected by `scripts/import_data.py`. Then run:

```powershell
python scripts/import_data.py
```

The importer appends records and commits each CSV file. Run it only against an empty `service_requests` table; do not rerun it on the populated table.

![NYC 311 Dashboard](screenshots/dashboard4.png)

## Project files

```text
app/dashboard.py          Streamlit dashboard
scripts/db_connection.py  PostgreSQL connection settings
scripts/import_data.py    CSV import utility
sql/schema.sql            Table definition for a fresh database
sql/analysis.sql          Exploratory SQL analysis
```

![NYC 311 Dashboard](screenshots/dashboard5.png)
## Tools

Python · PostgreSQL · Streamlit · pandas · Plotly
