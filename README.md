# Business Analytics Copilot

A modular Streamlit app for exploring user-uploaded CSV and Excel datasets. It profiles columns, highlights data quality issues, proposes reviewable cleaning actions, and provides interactive charts, descriptive statistics, data-driven recommendations, evidence-based observations, and exports.

## Run locally

Python 3.12 is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app also supports legacy `.xls` files through `xlrd`. If an Excel workbook contains multiple sheets, the first sheet is loaded.

## Interface

The workspace uses grouped sidebar navigation, a compact header for overview, workspace, analysis, insights, and reports, and a light/dark theme toggle. **Reports** is an alternate entry to the existing export page. Layouts adapt for smaller screens; on narrow mobile screens, use the sidebar menu for navigation.

## Workflow

1. Open **Dataset Upload** and choose a CSV, `.xlsx`, or `.xls` file.
2. Review **Data Overview** and **Data Quality**.
3. In **Data Cleaning**, select any missing-value, formatting, type conversion, duplicate, outlier, or column-removal actions and submit them explicitly.
4. Review the separate cleaned dataset and its audit trail in **Cleaning Report**.
5. Explore **Exploratory Data Analysis**, **Statistical Analysis**, **AI Recommendations**, and **Business Insights**.
6. Download the cleaned data, profile, cleaning report, PDF summary, and supported PNG charts from **Export Results**.

## Data handling

- The uploaded DataFrame is retained unchanged in the active Streamlit session. Cleaning starts from a deep copy.
- No rows are removed and no columns are dropped unless the user selects and submits those actions.
- Outlier detection is diagnostic. Outliers are retained by default.
- Recommendations are generated locally from column names, types, and observed data. They are heuristic suggestions, not externally generated AI claims or causal conclusions.
- Files are processed in memory; the app does not persist uploaded datasets to disk or use an external API.

## Project layout

```text
streamlit_app.py
modules/
  data_loader.py
  data_profiler.py
  data_quality.py
  data_cleaner.py
  eda.py
  statistical_analysis.py
  recommendation_engine.py
  business_insights.py
  export_reports.py
assets/style.css
tests/test_data_cleaner.py
```

## Tests

```powershell
python -m pytest
```
