"""Reproducible configuration and result schema for the test-particle platform."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Iterable

from .particles import ParticleResult


@dataclass(frozen=True)
class FieldConfiguration:
    kind: str
    radius: float
    field_strength: float

    def __post_init__(self) -> None:
        if self.kind not in {"spheromak", "uniform", "quadrupole"}:
            raise ValueError("unsupported field configuration")
        if not isfinite(self.radius) or self.radius <= 0.0:
            raise ValueError("radius must be finite and positive")
        if not isfinite(self.field_strength) or self.field_strength <= 0.0:
            raise ValueError("field_strength must be finite and positive")


@dataclass(frozen=True)
class ParticleConfiguration:
    speed: float
    charge_to_mass: float
    dt: float
    max_steps: int
    count: int

    def __post_init__(self) -> None:
        if not isfinite(self.speed) or self.speed <= 0.0:
            raise ValueError("speed must be finite and positive")
        if not isfinite(self.charge_to_mass) or self.charge_to_mass <= 0.0:
            raise ValueError("charge_to_mass must be finite and positive")
        if not isfinite(self.dt) or self.dt <= 0.0:
            raise ValueError("dt must be finite and positive")
        if self.max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        if self.count < 1:
            raise ValueError("count must be at least 1")


@dataclass(frozen=True)
class ExperimentMetrics:
    particle_count: int
    retained_fraction: float
    escaped_fraction: float
    mean_exit_time: float | None
    mean_energy_drift: float
    maximum_relative_energy_drift: float
    max_steps_executed: int
    normalized_simulation_time: float


def summarize_experiment(
    results: Iterable[ParticleResult],
    dt: float,
) -> ExperimentMetrics:
    """Summarize test-particle runs with explicit, normalized conventions."""
    items = tuple(results)
    if not items:
        raise ValueError("at least one particle result is required")
    if not isfinite(dt) or dt <= 0.0:
        raise ValueError("dt must be finite and positive")

    escaped = tuple(item for item in items if item.departed)
    retained = len(items) - len(escaped)
    exit_times = tuple(
        item.departure_time
        if item.departure_time is not None
        else item.departure_step * dt
        for item in escaped
        if item.departure_step is not None
    )
    energy_drifts = tuple(
        (
            item.kinetic_energy_final - item.kinetic_energy_initial
        ) / item.kinetic_energy_initial
        if item.kinetic_energy_initial > 0.0
        else 0.0
        for item in items
    )
    abs_drifts = tuple(abs(value) for value in energy_drifts)
    max_steps = max(
        (item.departure_step if item.departure_step is not None else len(item.trajectory) - 1)
        for item in items
    )

    return ExperimentMetrics(
        particle_count=len(items),
        retained_fraction=retained / len(items),
        escaped_fraction=len(escaped) / len(items),
        mean_exit_time=sum(exit_times) / len(exit_times) if exit_times else None,
        mean_energy_drift=sum(energy_drifts) / len(energy_drifts),
        maximum_relative_energy_drift=max(abs_drifts),
        max_steps_executed=max_steps,
        normalized_simulation_time=max_steps * dt,
    )
