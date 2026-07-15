# Growth & Retention Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://python.org) [![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io) [![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org) [![Plotly](https://img.shields.io/badge/Plotly-interactive-3F4F75?logo=plotly&logoColor=white)](https://plotly.com)
## Live application

**Streamlit dashboard:** https://growth-intelligence-platform.streamlit.app/

**GitHub repository:**https://github.com/Aakanshak/growth-intelligence-platform

## The story

A SaaS revenue slowdown starts as a finance question, becomes a product-behavior investigation, and ends with an experiment decision. This portfolio project follows that entire analytical arc on deterministic synthetic data: diagnose MRR and segment churn, isolate an onboarding activation failure with survival and logistic models, then validate a redesigned flow with a powered A/B test and guardrails.

## Key findings

- **$102,243** of MRR was lost at churn events across the 18-month observation window.
- Users skipping onboarding step 3 churned at **3.22x** the rate of completers (50.1% vs 15.6%).
- **Enterprise / SMB** had the highest observed churn rate at **38.4%**; segment differences were statistically significant (p=4.47e-30).
- The simulated test delivered a **5.2%** D30 lift (p=0.0020); recommendation: **SHIP**.

> These values are regenerated from the data by `src/reporting.py`; they are not manually maintained claims.

## Architecture

```mermaid
flowchart LR
  G[Deterministic generator] --> D[(CSV + Parquet)]
  D --> Q[DuckDB SQL]
  D --> P[Reusable Python analysis]
  Q --> P
  P --> N[Three notebooks]
  P --> M[Decision documents]
  P --> S[Three-tab Streamlit app]
```

## Repository map

- `data/`: generator plus generated tables
- `sql/`: revenue waterfall, cohort retention, and onboarding funnel
- `src/`: shared analytical and experiment logic
- `notebooks/`: business, product, and experiment walkthroughs
- `docs/`: dynamically generated executive memo, PRD, and experiment readout
- `app/`: interactive Plotly dashboard and A/B simulator

## Run locally

```bash
pip install -r requirements.txt
python data/generate_data.py
streamlit run app/streamlit_app.py
```

The generator writes CSV and Parquet assets, verifies the 500K-event and approximately 3x churn-signal quality gates, runs all analyses, and refreshes this README and the three decision documents.

## Live app

[Open the deployed dashboard](https://your-streamlit-app-url.streamlit.app) *(deployment placeholder)*
