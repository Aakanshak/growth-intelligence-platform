"""Deterministic synthetic SaaS data used by every project layer."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


def _write(df: pd.DataFrame, name: str, output_dir: Path) -> None:
    df.to_csv(output_dir / f"{name}.csv", index=False)
    df.to_parquet(output_dir / f"{name}.parquet", index=False)


def generate_dataset(seed: int = 42, output_dir: Path | str | None = None) -> dict[str, pd.DataFrame]:
    """Create 5K users, 18 months of billing, and at least 500K events."""
    rng, fake = np.random.default_rng(seed), Faker()
    Faker.seed(seed)
    output_dir = Path(output_dir or DATA_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    n = 5_000
    months = pd.date_range("2024-01-01", periods=18, freq="MS")

    signup_offsets = rng.integers(0, 365, n)
    users = pd.DataFrame({
        "user_id": [f"U{i:05d}" for i in range(1, n + 1)],
        "signup_date": pd.Timestamp("2024-01-01") + pd.to_timedelta(signup_offsets, unit="D"),
        "plan_tier": rng.choice(["Free", "Pro", "Enterprise"], n, p=[.51, .39, .10]),
        "acquisition_channel": rng.choice(["Organic", "Paid Search", "Content", "Referral", "Partner"], n, p=[.30, .25, .19, .16, .10]),
        "company_size_segment": rng.choice(["SMB", "Mid-Market", "Enterprise"], n, p=[.61, .27, .12]),
    })

    engagement = np.clip(rng.beta(2.2, 2.0, n), .03, .99)
    step3_probability = np.clip(.30 + .58 * engagement + .08 * (users.company_size_segment != "SMB"), .20, .94)
    completed_step3 = rng.random(n) < step3_probability
    # The critical signal: non-completers have a 3x base churn probability.
    churn_probability = np.where(completed_step3, .16, .48)
    churn_probability *= np.where(users.company_size_segment.eq("SMB"), 1.22, .72)
    churn_probability *= np.where(engagement < .35, 1.20, .90)
    churn_probability = np.clip(churn_probability, .04, .78)
    will_churn = rng.random(n) < churn_probability
    available_months = 18 - users.signup_date.dt.to_period("M").apply(lambda x: x.ordinal - pd.Period("2024-01").ordinal).to_numpy()
    churn_age = np.minimum(rng.geometric(.20, n), np.maximum(available_months - 1, 1))

    price = {"Free": 0.0, "Pro": 79.0, "Enterprise": 399.0}
    billing_rows: list[dict] = []
    for i, u in users.iterrows():
        start = max(0, u.signup_date.to_period("M").ordinal - pd.Period("2024-01").ordinal)
        current_mrr = price[u.plan_tier]
        for age, month in enumerate(months[start:]):
            if will_churn[i] and age > churn_age[i]:
                break
            status = "active"
            if will_churn[i] and age == churn_age[i]:
                status, current_mrr = "churned", 0.0
            elif age > 1 and rng.random() < (.035 if u.plan_tier != "Free" else .055):
                status, current_mrr = "expanded", current_mrr + (29 if u.plan_tier == "Pro" else 79 if u.plan_tier == "Enterprise" else 39)
            elif age > 1 and current_mrr > 0 and rng.random() < .025:
                status, current_mrr = "contracted", max(price[u.plan_tier] * .6, current_mrr - 29)
            billing_rows.append({"user_id": u.user_id, "month": month, "mrr": round(current_mrr, 2), "plan_tier": u.plan_tier, "status": status})
    billing = pd.DataFrame(billing_rows)

    onboarding = []
    for i, u in users.iterrows():
        steps = 5 if completed_step3[i] else 2
        onboarding.append((u.user_id, u.signup_date, "signup", f"S-{i:05d}-000"))
        for step in range(1, steps + 1):
            onboarding.append((u.user_id, u.signup_date + pd.Timedelta(hours=step * 5), f"onboarding_step_{step}", f"S-{i:05d}-000"))
        if completed_step3[i]:
            onboarding.append((u.user_id, u.signup_date + pd.Timedelta(hours=16), "invite_teammate", f"S-{i:05d}-000"))

    # Product activity is vectorized; engagement controls both volume and feature mix.
    counts = np.maximum(70, rng.poisson(93 + engagement * 35)).astype(int)
    owner = np.repeat(np.arange(n), counts)
    total = len(owner)
    day_offset = (rng.beta(1.2, 2.4, total) * 165).astype(int)
    feature_draw = rng.random(total)
    names = np.where(feature_draw < .43, "feature_a_used", np.where(feature_draw < .70, "feature_b_used", np.where(feature_draw < .88, "feature_c_used", np.where(feature_draw < .96, "upgrade_click", "churn_survey_submitted"))))
    activity = pd.DataFrame({
        "user_id": users.user_id.to_numpy()[owner],
        "event_timestamp": users.signup_date.to_numpy()[owner] + pd.to_timedelta(day_offset, unit="D") + pd.to_timedelta(rng.integers(0, 86400, total), unit="s"),
        "event_name": names,
        "session_id": [f"S-{i:05d}-{j // 6:04d}" for i, j in zip(owner, np.concatenate([np.arange(c) for c in counts]))],
    })
    events = pd.concat([pd.DataFrame(onboarding, columns=activity.columns), activity], ignore_index=True).sort_values(["user_id", "event_timestamp"])

    _write(users, "users", output_dir); _write(billing, "billing", output_dir); _write(events, "events", output_dir)
    return {"users": users, "billing": billing, "events": events}


def signal_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    completion = data["events"].event_name.eq("onboarding_step_3").groupby(data["events"].user_id).any()
    churn = data["billing"].status.eq("churned").groupby(data["billing"].user_id).any()
    frame = pd.DataFrame({"completed_step_3": completion, "churned": churn}).fillna(False)
    return frame.groupby("completed_step_3").churned.agg(["mean", "sum", "count"])
