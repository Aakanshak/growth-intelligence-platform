from pathlib import Path
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.data_gen import generate_dataset
from src.revenue_analysis import run_revenue_analysis
from src.retention_analysis import run_retention_analysis
from src.ab_test import calculate_sample_size,simulate_ab_test

st.set_page_config(page_title="Growth & Retention Intelligence",page_icon="📈",layout="wide")
@st.cache_data(show_spinner="Preparing the intelligence layer...")
def load_analysis():
    if not (ROOT/"data/users.parquet").exists(): generate_dataset()
    return run_revenue_analysis(),run_retention_analysis()

rev,ret=load_analysis()
with st.sidebar:
    st.title("Growth & Retention Intelligence")
    st.caption("One SaaS signal, investigated from revenue diagnosis through causal validation.")
    st.markdown("### Decision documents")
    for label,name in [("Executive memo","exec_memo.md"),("Product PRD","product_prd.md"),("Experiment readout","experiment_readout.md")]:
        with st.expander(label): st.markdown((ROOT/"docs"/name).read_text(encoding="utf-8"))
    st.caption("Synthetic portfolio data • deterministic seed 42")

st.title("Growth & Retention Intelligence Platform")
tabs=st.tabs(["1 · Diagnose","2 · Investigate","3 · Validate"])
with tabs[0]:
    latest=rev["waterfall"].iloc[-1]; a,b,c=st.columns(3); a.metric("Current MRR",f"${latest.net_mrr:,.0f}"); b.metric("Cumulative churned MRR",f"${rev['waterfall'].churned_mrr.sum():,.0f}"); c.metric("Segment chi-square p",f"{rev['chi_square']['p_value']:.2g}")
    wf=rev["waterfall"]; fig=go.Figure()
    for col,label,color in [("new_mrr","New MRR","#2DD4BF"),("expansion_mrr","Expansion","#60A5FA"),("contraction_mrr","Contraction","#F59E0B"),("churned_mrr","Churned","#F43F5E")]: fig.add_bar(x=wf.month,y=(-wf[col] if col in ["contraction_mrr","churned_mrr"] else wf[col]),name=label,marker_color=color)
    fig.add_scatter(x=wf.month,y=wf.net_mrr,name="Net MRR",mode="lines+markers",yaxis="y2",line=dict(color="#A78BFA",width=3)); fig.update_layout(title="Monthly MRR movements and ending MRR",barmode="relative",yaxis2=dict(overlaying="y",side="right",title="Ending MRR")); st.plotly_chart(fig,width="stretch")
    l,r=st.columns([1.4,1]); cohort=rev["cohort_retention"]; l.plotly_chart(px.imshow(cohort,zmin=0,zmax=1,aspect="auto",color_continuous_scale="Teal",labels={"color":"Retention"},title="Signup cohort retention"),width="stretch")
    seg=rev["segment_churn"]; r.plotly_chart(px.bar(seg,x="mean",y="segment",orientation="h",text_auto=".1%",title="Churn by segment",labels={"mean":"Churn rate","segment":""}),width="stretch")
with tabs[1]:
    funnel=ret["funnel"]; st.plotly_chart(px.funnel(funnel,x="users",y="step",title="Onboarding conversion funnel"),width="stretch")
    l,r=st.columns(2); curves=pd.concat([d.assign(group=k) for k,d in ret["survival_curves"].items()]); l.plotly_chart(px.line(curves,x="day",y="survival_probability",color="group",title=f"Retention survival curves · log-rank p={ret['logrank_p_value']:.2g}"),width="stretch")
    odds=ret["odds_ratios"]; fig=px.bar(odds,x="odds_ratio",y="feature",orientation="h",error_x=odds.ci_high-odds.odds_ratio,error_x_minus=odds.odds_ratio-odds.ci_low,title="Adjusted odds of D30 retention"); fig.add_vline(x=1,line_dash="dash"); r.plotly_chart(fig,width="stretch")
with tabs[2]:
    st.subheader("Interactive A/B test simulator")
    c1,c2,c3=st.columns(3); baseline=c1.slider("Baseline D30 retention",.30,.80,.62,.01); lift=c2.slider("True absolute lift",.01,.12,.05,.01); n=c3.slider("Users per arm",200,5000,1600,100)
    result=simulate_ab_test(n,baseline,lift); required=calculate_sample_size(baseline,lift)
    a,b,c,d=st.columns(4); a.metric("Required per arm",f"{required:,}"); b.metric("Observed lift",f"{result['effect_size']:.1%}"); c.metric("p-value",f"{result['p_value']:.4f}"); d.metric("95% CI",f"{result['ci_low']:.1%} to {result['ci_high']:.1%}")
    rates=pd.DataFrame({"group":["Control","Treatment"],"retention":[result["control_rate"],result["treatment_rate"]]}); l,r=st.columns(2); l.plotly_chart(px.bar(rates,x="group",y="retention",text_auto=".1%",range_y=[0,1],title="D30 retention result"),width="stretch")
    checks=pd.DataFrame({"period":["Week 1","Week 4"],"lift":[result["week1_lift"],result["week4_lift"]]}); r.plotly_chart(px.bar(checks,x="period",y="lift",text_auto=".1%",title="Novelty-effect check"),width="stretch")
    st.info(f"Support guardrail: {result['support_control']:.3f} vs {result['support_treatment']:.3f} tickets/user (p={result['support_guardrail_p_value']:.3f}).")
