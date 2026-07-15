"""Generate decision documents from computed analysis outputs."""
from pathlib import Path
from .revenue_analysis import run_revenue_analysis
from .retention_analysis import run_retention_analysis
from .ab_test import calculate_sample_size,simulate_ab_test

ROOT=Path(__file__).resolve().parents[1]
def generate_docs(data_dir=ROOT/"data",docs_dir=ROOT/"docs"):
    docs_dir=Path(docs_dir); docs_dir.mkdir(exist_ok=True); rev=run_revenue_analysis(data_dir); ret=run_retention_analysis(data_dir); ab=simulate_ab_test(); required=calculate_sample_size()
    top=rev["segment_churn"].iloc[0]; latest=rev["waterfall"].iloc[-1]; churned=rev["waterfall"].churned_mrr.sum(); step3=ret["funnel"].query("step == 'Onboarding step 3'").users.iloc[0]; signup=ret["funnel"].users.iloc[0]; odds=ret["odds_ratios"].set_index("feature").loc["completed_step_3"]
    memo=f"""# Executive memo: Revenue retention diagnosis\n\n**To:** VP, Growth | **Decision:** Prioritize onboarding activation for the highest-risk segment\n\nAcross the observed 18-month window, **${churned:,.0f} in MRR was lost at churn events**. Current MRR is **${latest.net_mrr:,.0f}**. Churn differs significantly across plan-tier x company-size segments (chi-square p={rev['chi_square']['p_value']:.3g}); **{top.segment}** is highest at **{top['mean']:.1%}** ({int(top['sum']):,}/{int(top['count']):,}).\n\nProduct evidence points to onboarding step 3. Users who skipped it churned at **{ret['churn_rates'][False]:.1%}**, versus **{ret['churn_rates'][True]:.1%}** among completers - a **{ret['risk_ratio']:.2f}x risk ratio**. Only **{step3/signup:.1%}** of signups reached the step.\n\n## Recommendation\n\nMove the teammate invitation/critical activation action earlier and validate it with a powered experiment. Track D30 retention as the primary outcome, completion as a leading indicator, and support contacts as a guardrail.\n"""
    prd=f"""# Product PRD: Accelerated team activation\n\n## Problem\n\nOnboarding step 3 is reached by **{step3/signup:.1%}** of signups. Skippers show **{ret['risk_ratio']:.2f}x** the observed churn risk; the survival-curve difference is significant (log-rank p={ret['logrank_p_value']:.3g}). In the adjusted D30 model, completion has an odds ratio of **{odds.odds_ratio:.2f}** (95% CI {odds.ci_low:.2f}-{odds.ci_high:.2f}). This is observational evidence, not a causal claim.\n\n## Proposed experience\n\nPlace the teammate invitation in step 2, explain the collaboration value, allow a visible skip, and send a contextual reminder after first feature use.\n\n## Success criteria\n\nPrimary: +5 percentage points in D30 retention. Secondary: step-3 completion and invited teammates. Guardrails: onboarding completion, time-to-value, and support tickets per user. Roll out only after a randomized test with at least **{required:,} users per arm**.\n"""
    decision="SHIP" if ab['p_value']<.05 and ab['ci_low']>0 and ab['support_guardrail_p_value']>.05 else "NO-SHIP"
    readout=f"""# Experiment readout: Accelerated team activation\n\n## Recommendation: {decision}\n\nThe simulated randomized test enrolled **{ab['n_per_group']:,} users per arm**. D30 retention was **{ab['control_rate']:.1%}** in control and **{ab['treatment_rate']:.1%}** in treatment, a **{ab['effect_size']:.1%}** lift (95% CI {ab['ci_low']:.1%} to {ab['ci_high']:.1%}; two-proportion z-test p={ab['p_value']:.4f}). The a-priori requirement for a 5pp lift at 80% power and α=.05 was **{required:,} per arm**.\n\nWeek-1 lift was **{ab['week1_lift']:.1%}** and week-4 lift was **{ab['week4_lift']:.1%}** (novelty comparison p={ab['novelty_p_value']:.4f}). Support contacts averaged {ab['support_control']:.3f} vs {ab['support_treatment']:.3f} per user (p={ab['support_guardrail_p_value']:.4f}), so the guardrail did not show a significant increase.\n\nThis is a synthetic validation exercise; production launch would require pre-registration, instrumentation QA, and monitoring after ramp.\n"""
    for name,text in [("exec_memo.md",memo),("product_prd.md",prd),("experiment_readout.md",readout)]: (docs_dir/name).write_text(text,encoding="utf-8")
    readme=f"""# Growth & Retention Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://python.org) [![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io) [![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org) [![Plotly](https://img.shields.io/badge/Plotly-interactive-3F4F75?logo=plotly&logoColor=white)](https://plotly.com)

## The story

A SaaS revenue slowdown starts as a finance question, becomes a product-behavior investigation, and ends with an experiment decision. This portfolio project follows that entire analytical arc on deterministic synthetic data: diagnose MRR and segment churn, isolate an onboarding activation failure with survival and logistic models, then validate a redesigned flow with a powered A/B test and guardrails.

## Key findings

- **${churned:,.0f}** of MRR was lost at churn events across the 18-month observation window.
- Users skipping onboarding step 3 churned at **{ret['risk_ratio']:.2f}x** the rate of completers ({ret['churn_rates'][False]:.1%} vs {ret['churn_rates'][True]:.1%}).
- **{top.segment}** had the highest observed churn rate at **{top['mean']:.1%}**; segment differences were statistically significant (p={rev['chi_square']['p_value']:.3g}).
- The simulated test delivered a **{ab['effect_size']:.1%}** D30 lift (p={ab['p_value']:.4f}); recommendation: **{decision}**.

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
"""
    (ROOT/"README.md").write_text(readme,encoding="utf-8")
    print(f"Revenue: ${churned:,.0f} churned MRR; highest segment {top.segment} ({top['mean']:.1%})")
    print(f"Product: step-3 risk ratio {ret['risk_ratio']:.2f}x; log-rank p={ret['logrank_p_value']:.3g}")
    print(f"Experiment: lift {ab['effect_size']:.1%}, p={ab['p_value']:.4f}, decision={decision}")
    return {"revenue":rev,"retention":ret,"experiment":ab}
