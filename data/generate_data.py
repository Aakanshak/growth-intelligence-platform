"""CLI entry point: generate all project data and verify the injected signal."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data_gen import generate_dataset, signal_summary
from src.reporting import generate_docs

if __name__ == "__main__":
    data = generate_dataset()
    summary = signal_summary(data)
    yes = summary.loc[True, "mean"]
    no = summary.loc[False, "mean"]
    print(f"Generated {len(data['users']):,} users, {len(data['billing']):,} billing rows, and {len(data['events']):,} events.")
    print("\nChurn by onboarding_step_3 completion:\n", summary.to_string(float_format=lambda x: f"{x:.3f}"))
    print(f"\nObserved churn risk ratio (not completed / completed): {no / yes:.2f}x")
    if len(data["events"]) < 500_000 or not 2.5 <= no / yes <= 3.5:
        raise RuntimeError("Generated data failed the event-volume or 3x churn-signal quality gate.")
    print("\nAnalysis layer results:")
    generate_docs(ROOT / "data", ROOT / "docs")
