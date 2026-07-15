from __future__ import annotations
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

ROOT = Path(__file__).resolve().parents[1]; DATA_DIR = ROOT/"data"; SQL_DIR = ROOT/"sql"

def _sql(name: str, data_dir: Path) -> pd.DataFrame:
    query=(SQL_DIR/name).read_text().replace("__DATA_DIR__", data_dir.as_posix())
    with duckdb.connect() as con: return con.execute(query).df()

def run_revenue_analysis(data_dir: Path|str=DATA_DIR) -> dict:
    data_dir=Path(data_dir); users=pd.read_csv(data_dir/"users.csv",parse_dates=["signup_date"]); billing=pd.read_csv(data_dir/"billing.csv",parse_dates=["month"])
    waterfall=_sql("revenue_waterfall.sql",data_dir); cohort_long=_sql("cohort_retention.sql",data_dir)
    cohort=cohort_long.pivot(index="cohort_month",columns="month_number",values="retention_rate")
    agg=billing.groupby("user_id").agg(last_month=("month","max"),frequency=("month","size"),monetary=("mrr","sum"),churned=("status",lambda s:s.eq("churned").any())).reset_index()
    agg["recency"]=(billing.month.max()-agg.last_month).dt.days
    for col, reverse in [("recency",True),("frequency",False),("monetary",False)]:
        pct=agg[col].rank(pct=True,method="first"); agg[col[0].upper()+"_score"]=(np.ceil(pct*5).clip(1,5) if not reverse else np.ceil((1-pct+.00001)*5).clip(1,5)).astype(int)
    agg["rfm_segment"]=agg[["R_score","F_score","M_score"]].astype(str).agg("".join,axis=1)
    detail=users.merge(agg,on="user_id"); detail["segment"]=detail.plan_tier+" / "+detail.company_size_segment
    rates=detail.groupby("segment").churned.agg(["mean","sum","count"]).reset_index().sort_values("mean",ascending=False)
    chi2,p,dof,_=chi2_contingency(pd.crosstab(detail.segment,detail.churned))
    return {"waterfall":waterfall,"cohort_retention":cohort,"cohort_long":cohort_long,"rfm":detail,"segment_churn":rates,"chi_square":{"statistic":chi2,"p_value":p,"dof":dof}}
