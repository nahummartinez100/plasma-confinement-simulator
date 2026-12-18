"""Run the small reproducible differential-evolution search."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from magconfine.optimizer import (
    Candidate,
    differential_evolution,
    independent_validation,
    write_optimization_results,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run bounded test-particle configuration search"
    )
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--population", type=int, default=12)
    parser.add_argument("--generations", type=int, default=8)
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "results" / "optimization.json"),
    )
    args = parser.parse_args()

    data = differential_evolution(
        seed=args.seed,
        population_size=args.population,
        generations=args.generations,
    )
    best_candidate_data = data["best"][0]["candidate"]
    best_candidate = Candidate(
        kind=best_candidate_data["kind"],
        radius=best_candidate_data["radius"],
        field_strength=best_candidate_data["field_strength"],
        gradient=best_candidate_data["gradient"],
    )
    data["independent_validation"] = independent_validation(best_candidate)
    output = Path(args.output)
    if not output.is_absolute():
        output = PROJECT_ROOT / output
    write_optimization_results(output, data)
    write_optimization_results(PROJECT_ROOT / "docs" / "optimization.json", data)
    print(json.dumps({
        "output": str(output),
        "evaluations": args.population * (args.generations + 1),
        "best": data["best"][0],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
