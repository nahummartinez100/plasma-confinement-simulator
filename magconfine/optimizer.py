"""Small reproducible differential-evolution search for test-particle fields."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from typing import Callable, Iterable

from .experiment import ExperimentMetrics, summarize_experiment
from .field import QuadrupoleField, SpheromakField, UniformField
from .particles import Particle, simulate_particle


KIND_BOUNDS = ("spheromak", "uniform", "quadrupole")
PARAMETER_BOUNDS = {
    "radius": (0.75, 1.25),
    "field_strength": (0.5, 2.5),
    "gradient": (0.5, 2.5),
}


@dataclass(frozen=True)
class Candidate:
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


@dataclass(frozen=True)
class CandidateResult:
    candidate: Candidate
    metrics: ExperimentMetrics
    score: float


def _field(candidate: Candidate):
    if candidate.kind == "spheromak":
        return SpheromakField(
            radius=candidate.radius,
            central_field=candidate.field_strength,
        )
    if candidate.kind == "uniform":
        return UniformField(
            radius=candidate.radius,
            central_field=candidate.field_strength,
        )
    return QuadrupoleField(
        radius=candidate.radius,
        gradient=candidate.gradient,
    )


def default_particles(candidate: Candidate) -> tuple[Particle, ...]:
    radius = candidate.radius
    speed = 0.35
    seeds = (
        (-0.55, 0.05, 0.05),
        (0.05, -0.45, 0.08),
        (0.35, 0.10, 0.42),
        (0.10, 0.38, -0.35),
    )
    particles = []
    for index, seed in enumerate(seeds):
        sign = -1.0 if index % 2 == 0 else 1.0
        position = tuple(component * radius for component in seed)
        velocity = (
            0.0,
            -sign * speed,
            sign * speed * 0.35,
        )
        particles.append(
            Particle(
                position=position,
                velocity=velocity,
                charge_to_mass=sign * 2.0,
                label=f"charge_{sign:+.0f}",
            )
        )
    return tuple(particles)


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

    mean_exit = metrics.mean_exit_time or 0.0
    retention = metrics.retained_fraction
    exit_ratio = min(mean_exit / (dt * max_steps), 1.0)
    field_strength = (
        candidate.field_strength
        if candidate.kind != "quadrupole"
        else candidate.gradient
    )
    energy_proxy = field_strength * field_strength * candidate.radius**3
    energy_penalty = min(energy_proxy / 10.0, 1.0)
    complexity = {
        "uniform": 0.0,
        "spheromak": 0.75,
        "quadrupole": 0.35,
    }[candidate.kind]
    numeric_penalty = min(metrics.maximum_relative_energy_drift, 0.25)
    score = (
        0.65 * retention
        + 0.25 * exit_ratio
        - 0.05 * energy_penalty
        - 0.04 * complexity
        - 0.01 * numeric_penalty
    )
    return CandidateResult(candidate=candidate, metrics=metrics, score=score)


def random_candidate(rng: random.Random) -> Candidate:
    kind = rng.choice(KIND_BOUNDS)
    radius = rng.uniform(*PARAMETER_BOUNDS["radius"])
    field_strength = rng.uniform(*PARAMETER_BOUNDS["field_strength"])
    gradient = (
        rng.uniform(*PARAMETER_BOUNDS["gradient"])
        if kind == "quadrupole"
        else 0.0
    )
    return Candidate(
        kind=kind,
        radius=radius,
        field_strength=field_strength,
        gradient=gradient,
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
                    target.candidate.radius
                    + 0.45
                    * (parent_a.radius - parent_c.radius)
                    + rng.uniform(-0.04, 0.04),
                ),
            )
            field_strength = min(
                PARAMETER_BOUNDS["field_strength"][1],
                max(
                    PARAMETER_BOUNDS["field_strength"][0],
                    target.candidate.field_strength
                    + 0.45
                    * (parent_a.field_strength - parent_c.field_strength)
                    + rng.uniform(-0.08, 0.08),
                ),
            )
            gradient = (
                min(
                    PARAMETER_BOUNDS["gradient"][1],
                    max(
                        PARAMETER_BOUNDS["gradient"][0],
                        target.candidate.gradient
                        + 0.45
                        * (parent_a.gradient - parent_c.gradient)
                        + rng.uniform(-0.08, 0.08),
                    ),
                )
                if kind == "quadrupole"
                else 0.0
            )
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
            "particle_count": 4,
            "dt": 0.004,
            "max_steps": 1000,
            "speed": 0.35,
            "charge_to_mass": 2.0,
            "radius_bounds": list(PARAMETER_BOUNDS["radius"]),
            "field_strength_bounds": list(PARAMETER_BOUNDS["field_strength"]),
            "objective": (
                "0.65*retained_fraction + 0.25*normalized_mean_exit_time "
                "- 0.05*magnetic_energy_proxy_penalty "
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
    alternate_seeds = (
        (-0.30, 0.20, 0.30),
        (0.25, -0.25, 0.20),
        (0.40, 0.15, -0.10),
        (-0.15, 0.35, -0.25),
    )
    runs = []
    target_time = 4.0
    for dt in dt_values:
        particles = []
        for index, seed in enumerate(alternate_seeds):
            sign = -1.0 if index % 2 == 0 else 1.0
            particles.append(
                Particle(
                    position=tuple(component * candidate.radius for component in seed),
                    velocity=(0.20 * sign, 0.25 * -sign, 0.10),
                    charge_to_mass=sign * 2.0,
                    label=f"validation_{sign:+.0f}",
                )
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
