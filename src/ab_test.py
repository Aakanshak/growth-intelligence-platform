from __future__ import annotations
from math import ceil
import numpy as np
from scipy.stats import norm
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest

def calculate_sample_size(baseline_retention=.62,lift=.05,alpha=.05,power=.80)->int:
    effect=abs(proportion_effectsize(baseline_retention+lift,baseline_retention))
    return ceil(NormalIndPower().solve_power(effect_size=effect,alpha=alpha,power=power,ratio=1))

def _difference_ci(x_t,n_t,x_c,n_c,alpha=.05):
    pt,pc=x_t/n_t,x_c/n_c; se=np.sqrt(pt*(1-pt)/n_t+pc*(1-pc)/n_c); z=norm.ppf(1-alpha/2)
    return pt-pc-z*se,pt-pc+z*se

def simulate_ab_test(n_per_group=1600,baseline_retention=.62,lift=.05,seed=42)->dict:
    rng=np.random.default_rng(seed); n=max(100,int(n_per_group)); half=n//2
    # A modest launch-week spike that settles to the durable requested effect.
    c1=rng.binomial(1,baseline_retention,half); t1=rng.binomial(1,min(.99,baseline_retention+lift+.025),half)
    c4=rng.binomial(1,baseline_retention,n-half); t4=rng.binomial(1,min(.99,baseline_retention+lift),n-half)
    xc,xt=int(c1.sum()+c4.sum()),int(t1.sum()+t4.sum()); z,p=proportions_ztest([xt,xc],[n,n]); low,high=_difference_ci(xt,n,xc,n)
    w1=t1.mean()-c1.mean(); w4=t4.mean()-c4.mean(); novelty_p=proportions_ztest([t1.sum(),t4.sum()],[half,n-half],value=c1.mean()-c4.mean())[1]
    support_c=rng.poisson(.12,n); support_t=rng.poisson(.12,n); se=np.sqrt(support_c.var(ddof=1)/n+support_t.var(ddof=1)/n); guardrail_p=2*norm.sf(abs((support_t.mean()-support_c.mean())/se))
    return {"n_per_group":n,"control_rate":xc/n,"treatment_rate":xt/n,"effect_size":xt/n-xc/n,"z_stat":z,"p_value":p,"ci_low":low,"ci_high":high,"week1_lift":w1,"week4_lift":w4,"novelty_p_value":novelty_p,"support_control":support_c.mean(),"support_treatment":support_t.mean(),"support_guardrail_p_value":guardrail_p}
