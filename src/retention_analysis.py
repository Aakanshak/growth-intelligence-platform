from __future__ import annotations
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from lifelines import KaplanMeierFitter
from lifelines.statistics import logrank_test

ROOT=Path(__file__).resolve().parents[1]; DATA_DIR=ROOT/"data"; SQL_DIR=ROOT/"sql"

def run_retention_analysis(data_dir: Path|str=DATA_DIR) -> dict:
    data_dir=Path(data_dir); users=pd.read_csv(data_dir/"users.csv",parse_dates=["signup_date"]); billing=pd.read_csv(data_dir/"billing.csv",parse_dates=["month"]); events=pd.read_csv(data_dir/"events.csv",parse_dates=["event_timestamp"])
    with duckdb.connect() as con: funnel=con.execute((SQL_DIR/"funnel_dropoff.sql").read_text().replace("__DATA_DIR__",data_dir.as_posix())).df()
    completion=events.assign(hit=events.event_name.eq("onboarding_step_3")).groupby("user_id").hit.any().rename("completed_step_3")
    last_month=billing.month.max(); churn_dates=billing.loc[billing.status.eq("churned")].groupby("user_id").month.min()
    surv=users.set_index("user_id")[["signup_date"]].join(completion).join(churn_dates.rename("churn_date")); surv["observed"]=surv.churn_date.notna(); surv["duration_days"]=(surv.churn_date.fillna(last_month)-surv.signup_date).dt.days.clip(lower=1)
    curves={}
    for flag,label in [(True,"Completed step 3"),(False,"Skipped step 3")]:
        g=surv[surv.completed_step_3.eq(flag)]; km=KaplanMeierFitter().fit(g.duration_days,g.observed,label=label); curves[label]=km.survival_function_.reset_index().rename(columns={label:"survival_probability","timeline":"day"})
    a=surv[surv.completed_step_3]; b=surv[~surv.completed_step_3]; logrank=logrank_test(a.duration_days,b.duration_days,event_observed_A=a.observed,event_observed_B=b.observed)
    early=events[(events.event_timestamp-events.user_id.map(users.set_index("user_id").signup_date)).dt.days<=30]
    counts=early[early.event_name.str.startswith("feature_")].pivot_table(index="user_id",columns="event_name",aggfunc="size",fill_value=0)
    model=users.set_index("user_id")[["signup_date"]].join(counts).fillna(0); model=model.join(completion).fillna({"completed_step_3":False}).join(churn_dates.rename("churn_date"))
    model["retained_d30"]=(model.churn_date.isna() | (model.churn_date >= model.signup_date+pd.Timedelta(days=30))).astype(int)
    features=["feature_a_used","feature_b_used","feature_c_used","completed_step_3"]
    X=model[features].astype(float); X[features[:3]]=(X[features[:3]]-X[features[:3]].mean())/X[features[:3]].std(); fit=sm.Logit(model.retained_d30,sm.add_constant(X)).fit(disp=False)
    ci=np.exp(fit.conf_int().loc[features]); odds=pd.DataFrame({"feature":features,"odds_ratio":np.exp(fit.params[features]),"ci_low":ci[0],"ci_high":ci[1],"p_value":fit.pvalues[features]}).reset_index(drop=True)
    churn_rates=surv.groupby("completed_step_3")["observed"].mean()
    return {"funnel":funnel,"survival_curves":curves,"logrank_p_value":logrank.p_value,"odds_ratios":odds,"churn_rates":churn_rates,"risk_ratio":churn_rates[False]/churn_rates[True]}
