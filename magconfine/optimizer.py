"""Small reproducible differential-evolution search for test-particle fields."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from functools import lru_cache
from math import isfinite, sqrt
from pathlib import Path
from typing import Callable, Iterable

from .experiment import ExperimentMetrics, summarize_experiment
from .field import QuadrupoleField, SpheromakField, UniformField
from .particles import Particle, ParticleResult, simulate_particle
from .protocol import make_particle_population


KIND_BOUNDS = ("spheromak", "uniform", "quadrupole")
PARAMETER_BOUNDS = {
    "radius": (0.75, 1.25),
    "target_rms_field": (1.0, 1.0),
}


@dataclass(frozen=True)
class Candidate:
    """A geometry candidate at fixed unit volume-RMS magnetic-field budget."""

    kind: str
    radius: float
    field_strength: float
    gradient: float = 0.0

    def __post_init__(self) -> None:
        if self.kind not in KIND_BOUNDS:
            raise ValueError("unsupported candidate kind")
        for name, value in (
            ("radius", self.radius),
            ("field_strength", self.field_strength),
            ("gradient", self.gradient),
        ):
            if not isfinite(value):
                raise ValueError(f"{name} must be finite")
        if not 0.75 <= self.radius <= 1.25:
            raise ValueError("radius is outside physical search bounds")
        if not 0.5 <= self.field_strength <= 2.5:
            raise ValueError("field_strength is outside search bounds")
        if not 0.0 <= self.gradient <= 2.5:
            raise ValueError("gradient is outside search bounds")
        if self.field_strength != 1.0:
            raise ValueError("optimizer field RMS budget is fixed at 1.0")
        if self.kind == "quadrupole" and self.gradient != 1.0:
            raise ValueError("quadrupole RMS-field budget is fixed at 1.0")
        if self.kind != "quadrupole" and self.gradient != 0.0:
            raise ValueError("gradient is only defined for quadrupole candidates")


@dataclass(frozen=True)
class CandidateResult:
    candidate: Candidate
    metrics: ExperimentMetrics
    score: float


def _field(candidate: Candidate):
    if candidate.kind == "spheromak":
        return SpheromakField(
            radius=candidate.radius,
            central_field=candidate.field_strength / _unit_spheromak_rms(),
        )
    if candidate.kind == "uniform":
        return UniformField(
            radius=candidate.radius,
            central_field=candidate.field_strength,
        )
    return QuadrupoleField(
        radius=candidate.radius,
        gradient=candidate.gradient / (candidate.radius * sqrt(6.0 / 5.0)),
    )


@lru_cache(maxsize=1)
def _unit_spheromak_rms() -> float:
    """Midpoint cubature of the unit-radius, unit-central-field sphere."""
    resolution = 28
    step = 2.0 / resolution
    total = 0.0
    count = 0
    field = SpheromakField(radius=1.0, central_field=1.0)
    for i in range(resolution):
        x = -1.0 + (i + 0.5) * step
        for j in range(resolution):
            y = -1.0 + (j + 0.5) * step
            for k in range(resolution):
                z = -1.0 + (k + 0.5) * step
                if x * x + y * y + z * z >= 1.0:
                    continue
                b = field.cartesian(x, y, z)
                total += sum(value * value for value in b)
                count += 1
    return sqrt(total / count)


def default_particles(candidate: Candidate) -> tuple[Particle, ...]:
    return make_particle_population(
        2026,
        24,
        radius=candidate.radius,
        speed=0.35,
        charge_to_mass_magnitude=2.0,
    )


def evaluate_candidate(
    candidate: Candidate,
    *,
    dt: float = 0.004,
    max_steps: int = 1000,
) -> CandidateResult:
    """Evaluate one candidate under one fixed test-particle protocol."""
    field = _field(candidate)
    results = tuple(
        simulate_particle(
            particle,
            field.cartesian,
            dt=dt,
            max_steps=max_steps,
            radius=candidate.radius,
        )
        for particle in default_particles(candidate)
    )
    metrics = summarize_experiment(results, dt)
    score = candidate_score(candidate, results, metrics, dt, max_steps)
    return CandidateResult(candidate=candidate, metrics=metrics, score=score)


def candidate_score(
    candidate: Candidate,
    results: Iterable[ParticleResult],
    metrics: ExperimentMetrics,
    dt: float,
    max_steps: int,
) -> float:
    """Score censored residence, retention, volume proxy and numeric drift."""
    items = tuple(results)
    if not items:
        raise ValueError("at least one particle result is required")
    if not isfinite(dt) or dt <= 0.0 or max_steps < 1:
        raise ValueError("dt and max_steps must define a positive horizon")
    horizon = dt * max_steps
    mean_residence_fraction = sum(
        (
            item.departure_time
            if item.departure_time is not None
            else item.departure_step * dt
            if item.departure_step is not None
            else horizon
        )
        for item in items
    ) / len(items) / horizon
    retention = metrics.retained_fraction
    energy_penalty = (candidate.radius / PARAMETER_BOUNDS["radius"][1]) ** 3
    complexity = {
        "uniform": 0.0,
        "spheromak": 0.75,
        "quadrupole": 0.35,
    }[candidate.kind]
    numeric_penalty = min(metrics.maximum_relative_energy_drift, 0.25)
    score = (
        0.65 * retention
        + 0.25 * mean_residence_fraction
        - 0.10 * energy_penalty
        - 0.04 * complexity
        - 0.01 * numeric_penalty
    )
    return score


def random_candidate(rng: random.Random) -> Candidate:
    kind = rng.choice(KIND_BOUNDS)
    radius = rng.uniform(*PARAMETER_BOUNDS["radius"])
    return Candidate(
        kind=kind,
        radius=radius,
        field_strength=1.0,
        gradient=1.0 if kind == "quadrupole" else 0.0,
    )


def differential_evolution(
    *,
    seed: int = 2026,
    population_size: int = 12,
    generations: int = 8,
    evaluator: Callable[[Candidate], CandidateResult] = evaluate_candidate,
) -> dict:
    """Run a bounded differential-evolution search and record every evaluation."""
    if population_size < 4:
        raise ValueError("population_size must be at least 4")
    if generations < 1:
        raise ValueError("generations must be at least 1")

    rng = random.Random(seed)
    population = [random_candidate(rng) for _ in range(population_size)]
    evaluated = [evaluator(candidate) for candidate in population]
    history = []

    for generation in range(generations):
        next_evaluated = []
        for index, target in enumerate(evaluated):
            choices = [item for item in range(population_size) if item != index]
            a, b, c = rng.sample(choices, 3)
            base = evaluated[a].candidate
            parent_a = evaluated[b].candidate
            parent_c = evaluated[c].candidate

            kind = target.candidate.kind
            if rng.random() < 0.25:
                kind = rng.choice(KIND_BOUNDS)
            radius = min(
                PARAMETER_BOUNDS["radius"][1],
                max(
                    PARAMETER_BOUNDS["radius"][0],
                    base.radius
                    + 0.45
                    * (parent_a.radius - parent_c.radius)
                    + rng.uniform(-0.04, 0.04),
                ),
            )
            field_strength = 1.0
            gradient = 1.0 if kind == "quadrupole" else 0.0
            trial = Candidate(
                kind=kind,
                radius=radius,
                field_strength=field_strength,
                gradient=gradient,
            )
            trial_result = evaluator(trial)
            winner = trial_result if trial_result.score > target.score else target
            next_evaluated.append(winner)

        evaluated = next_evaluated
        best = max(evaluated, key=lambda item: item.score)
        history.append(
            {
                "generation": generation + 1,
                "best_score": best.score,
                "candidate": asdict(best.candidate),
                "metrics": asdict(best.metrics),
            }
        )

    ranked = sorted(evaluated, key=lambda item: item.score, reverse=True)
    baselines = [
        Candidate("spheromak", 1.0, 1.0),
        Candidate("uniform", 1.0, 1.0),
        Candidate("quadrupole", 1.0, 1.0, 1.0),
    ]
    return {
        "schema_version": 1,
        "protocol": {
            "seed": seed,
            "population_size": population_size,
            "generations": generations,
            "particle_count": 24,
            "dt": 0.004,
            "max_steps": 1000,
            "speed": 0.35,
            "charge_to_mass": 2.0,
            "radius_bounds": list(PARAMETER_BOUNDS["radius"]),
            "field_budget": "equal volume-averaged RMS |B| = 1",
            "objective": (
                "0.65*retained_fraction + 0.25*censored_mean_residence_fraction "
                "- 0.10*relative_magnetic_energy_proxy "
                "- 0.04*complexity_penalty - 0.01*numeric_drift_penalty"
            ),
        },
        "history": history,
        "baselines": [
            {
                "candidate": asdict(result.candidate),
                "score": result.score,
                "metrics": asdict(result.metrics),
            }
            for result in (evaluator(candidate) for candidate in baselines)
        ],
        "best": [
            {
                "candidate": asdict(result.candidate),
                "score": result.score,
                "metrics": asdict(result.metrics),
            }
            for result in ranked[:5]
        ],
        "limitations": [
            "No test-particle retention result is evidence for collective plasma confinement.",
            "This search uses analytic fields and test particles only.",
            "The spheromak is a force-free benchmark, not a complete reactor equilibrium.",
            "The quadrupole is a local vacuum-field model, not a coil design or MHD equilibrium.",
            "Search varies analytic field family and radius only; there are no continuous shape variables or coil-current variables.",
            "The score normalizes only the declared particle protocol; it does not include reactor power, radiation, materials, stability, or coils.",
        ],
    }


def independent_validation(
    candidate: Candidate,
    *,
    dt_values: tuple[float, ...] = (0.002, 0.001),
) -> dict:
    """Repeat the candidate with a finer Boris step and a separate seed set."""
    field = _field(candidate)
    runs = []
    target_time = 4.0
    for dt in dt_values:
        particles = make_particle_population(
            909,
            24,
            radius=candidate.radius,
            speed=0.35,
            charge_to_mass_magnitude=2.0,
        )
        results = tuple(
            simulate_particle(
                particle,
                field.cartesian,
                dt=dt,
                max_steps=max(1000, round(target_time / dt)),
                radius=candidate.radius,
            )
            for particle in particles
        )
        metrics = summarize_experiment(results, dt)
        runs.append({
            "dt": dt,
            "metrics": asdict(metrics),
        })
    return {
        "candidate": asdict(candidate),
        "alternate_initial_conditions": True,
        "runs": runs,
        "caution": (
            "Agreement here is only numerical consistency for test particles; "
            "it is not a collective-plasma or reactor validation."
        ),
    }


def write_optimization_results(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
