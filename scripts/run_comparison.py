"""Run the corrected optimizer and equal-budget comparison experiment."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from magconfine.comparison import compare_fields
from magconfine.optimizer import (
    Candidate,
    differential_evolution,
    independent_validation,
    write_optimization_results,
)


def main() -> None:
    optimization = differential_evolution(
        seed=2026,
        population_size=12,
        generations=8,
    )
    best_data = optimization["best"][0]["candidate"]
    best = Candidate(**best_data)
    optimization["independent_validation"] = independent_validation(best)
    comparison = compare_fields(best)
    write_optimization_results(
        PROJECT_ROOT / "results" / "optimization.json",
        optimization,
    )
    write_optimization_results(
        PROJECT_ROOT / "docs" / "optimization.json",
        optimization,
    )
    write_optimization_results(
        PROJECT_ROOT / "results" / "equal_budget_comparison.json",
        comparison,
    )
    write_optimization_results(
        PROJECT_ROOT / "docs" / "equal_budget_comparison.json",
        comparison,
    )
    print(f"Best bounded candidate: {best}")
    print(f"Optimizer score: {optimization['best'][0]['score']:.6f}")
    print("Equal-budget comparison:")
    for row in comparison["summary"]:
        print(
            f"{row['configuration']:30s} dt={row['dt']:.4f} "
            f"retained={row['retained']}/{row['particles']} "
            f"({row['retained_fraction']:.1%})"
        )


if __name__ == "__main__":
    main()
