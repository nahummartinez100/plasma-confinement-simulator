"""Equal-budget, reproducible comparison protocol for analytic test-particle fields."""

from __future__ import annotations

import time
from dataclasses import asdict
from datetime import datetime, timezone
from math import sqrt

from .experiment import summarize_experiment
from .field import QuadrupoleField, SpheromakField, UniformField
from .optimizer import Candidate, _unit_spheromak_rms, evaluate_candidate
from .particles import Particle, simulate_particle
from .protocol import make_particle_population


DOMAIN_RADIUS = 1.0
TARGET_RMS_FIELD = 1.0
PARTICLE_SPEED = 0.35
CHARGE_TO_MASS = 2.0
PARTICLES_PER_SEED = 24
SEEDS = (11, 22, 33)
TIME_HORIZON = 4.0
TIME_STEPS = (0.004, 0.002)


def field_rms(field, resolution: int = 24) -> float:
    """Estimate volume RMS field using midpoint cubature in a fixed sphere."""
    if resolution < 4:
        raise ValueError("resolution must be at least 4")
    step = 2.0 * DOMAIN_RADIUS / resolution
    total = 0.0
    count = 0
    for i in range(resolution):
        x = -DOMAIN_RADIUS + (i + 0.5) * step
        for j in range(resolution):
            y = -DOMAIN_RADIUS + (j + 0.5) * step
            for k in range(resolution):
                z = -DOMAIN_RADIUS + (k + 0.5) * step
                if x * x + y * y + z * z >= DOMAIN_RADIUS**2:
                    continue
                b = field.cartesian(x, y, z)
                total += sum(component * component for component in b)
                count += 1
    return sqrt(total / count)


def normalized_field(kind: str):
    """Create each field with the same radius and volume-RMS magnetic budget."""
    if kind == "uniform":
        return UniformField(DOMAIN_RADIUS, TARGET_RMS_FIELD)
    if kind == "spheromak":
        return SpheromakField(
            DOMAIN_RADIUS,
            TARGET_RMS_FIELD / _unit_spheromak_rms(),
        )
    if kind == "quadrupole":
        return QuadrupoleField(
            DOMAIN_RADIUS,
            TARGET_RMS_FIELD / sqrt(6.0 / 5.0),
        )
    raise ValueError("unsupported comparison field")


def comparison_particles(seed: int) -> tuple[Particle, ...]:
    """Return identical-energy, charge-balanced random starts for all fields."""
    return make_particle_population(
        seed,
        PARTICLES_PER_SEED,
        radius=DOMAIN_RADIUS,
        speed=PARTICLE_SPEED,
        charge_to_mass_magnitude=CHARGE_TO_MASS,
    )


def field_equation_checks(kind: str) -> dict:
    """Finite-difference residuals for div(B) and the model's curl relation."""
    field = normalized_field(kind)
    points = ((0.17, 0.21, 0.13), (-0.31, 0.12, 0.27), (0.22, -0.29, -0.18))
    h = 1.0e-5
    max_divergence = 0.0
    max_curl_residual = 0.0
    expected_lambda = (
        4.493409457909064 / DOMAIN_RADIUS if kind == "spheromak" else 0.0
    )
    for point in points:
        derivatives = []
        for axis in range(3):
            plus = list(point)
            minus = list(point)
            plus[axis] += h
            minus[axis] -= h
            b_plus = field.cartesian(*plus)
            b_minus = field.cartesian(*minus)
            derivatives.append(
                tuple((b_plus[i] - b_minus[i]) / (2.0 * h) for i in range(3))
            )
        divergence = sum(derivatives[axis][axis] for axis in range(3))
        curl = (
            derivatives[1][2] - derivatives[2][1],
            derivatives[2][0] - derivatives[0][2],
            derivatives[0][1] - derivatives[1][0],
        )
        b = field.cartesian(*point)
        residual = tuple(curl[i] - expected_lambda * b[i] for i in range(3))
        max_divergence = max(max_divergence, abs(divergence))
        max_curl_residual = max(
            max_curl_residual,
            sqrt(sum(component * component for component in residual)),
        )
    return {
        "finite_difference_step": h,
        "max_abs_divergence": max_divergence,
        "max_curl_relation_residual": max_curl_residual,
        "expected_curl_relation": (
            "curl(B)=lambda*B" if kind == "spheromak" else "curl(B)=0"
        ),
    }


def compare_fields(
    optimizer_candidate: Candidate,
    *,
    seeds: tuple[int, ...] = SEEDS,
    time_steps: tuple[float, ...] = TIME_STEPS,
) -> dict:
    """Run same starts, domain, speed, field RMS and time across three fields."""
    candidate_field = normalized_field(optimizer_candidate.kind)
    candidate_result = evaluate_candidate(optimizer_candidate)
    configurations = {
        "uniform": normalized_field("uniform"),
        "spheromak_initial": normalized_field("spheromak"),
        "optimizer_best_equal_budget": candidate_field,
    }

    runs = []
    for dt in time_steps:
        max_steps = round(TIME_HORIZON / dt)
        for seed in seeds:
            particles = comparison_particles(seed)
            for name, magnetic_field in configurations.items():
                started = time.perf_counter()
                results = tuple(
                    simulate_particle(
                        particle,
                        magnetic_field.cartesian,
                        dt=dt,
                        max_steps=max_steps,
                        radius=DOMAIN_RADIUS,
                    )
                    for particle in particles
                )
                elapsed = time.perf_counter() - started
                metrics = summarize_experiment(results, dt)
                runs.append({
                    "configuration": name,
                    "seed": seed,
                    "dt": dt,
                    "particle_count": len(particles),
                    "metrics": asdict(metrics),
                    "wall_seconds": elapsed,
                })

    summary = []
    for name in configurations:
        for dt in time_steps:
            selected = [
                run for run in runs
                if run["configuration"] == name and run["dt"] == dt
            ]
            total_particles = sum(run["particle_count"] for run in selected)
            retained = sum(
                run["metrics"]["particle_count"]
                * run["metrics"]["retained_fraction"]
                for run in selected
            )
            exit_weighted_sum = sum(
                run["metrics"]["mean_exit_time"]
                * round(
                    run["particle_count"]
                    * run["metrics"]["escaped_fraction"]
                )
                for run in selected
                if run["metrics"]["mean_exit_time"] is not None
            )
            escaped_count = sum(
                round(run["particle_count"] * run["metrics"]["escaped_fraction"])
                for run in selected
            )
            summary.append({
                "configuration": name,
                "dt": dt,
                "particles": total_particles,
                "retained": round(retained),
                "retained_fraction": retained / total_particles,
                "mean_exit_time_of_escaped": (
                    exit_weighted_sum / escaped_count if escaped_count else None
                ),
                "mean_wall_seconds_per_seed": (
                    sum(run["wall_seconds"] for run in selected) / len(selected)
                ),
                "maximum_energy_drift": max(
                    run["metrics"]["maximum_relative_energy_drift"]
                    for run in selected
                ),
            })

    budget = {
        kind: {
            "rms_resolution_24": field_rms(normalized_field(kind), resolution=24),
            "rms_resolution_36": field_rms(normalized_field(kind), resolution=36),
        }
        for kind in ("uniform", "spheromak", "quadrupole")
    }
    return {
        "title": "Comparación de campos magnéticos con presupuesto equivalente",
        "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "protocol": {
            "domain_radius": DOMAIN_RADIUS,
            "target_volume_rms_field": TARGET_RMS_FIELD,
            "particle_speed": PARTICLE_SPEED,
            "kinetic_energy_each": 0.5 * PARTICLE_SPEED**2,
            "charge_to_mass_magnitude": CHARGE_TO_MASS,
            "particles_per_seed": PARTICLES_PER_SEED,
            "seeds": list(seeds),
            "time_horizon": TIME_HORIZON,
            "time_steps": list(time_steps),
            "normalization": (
                "volume-averaged RMS |B| in the same spherical domain; "
                "midpoint Cartesian cubature"
            ),
        },
        "optimized_candidate_original": asdict(optimizer_candidate),
        "optimized_candidate_unconstrained_metrics": asdict(
            candidate_result.metrics
        ),
        "budget_checks": budget,
        "field_equation_checks": {
            kind: field_equation_checks(kind)
            for kind in ("uniform", "spheromak", "quadrupole")
        },
        "summary": summary,
        "runs": runs,
        "interpretation": {
            "optimizer_candidate_geometry": (
                f"The saved best candidate is a {optimizer_candidate.kind}. "
                "Its radius is mapped to the common study volume and its RMS "
                "field is set to the common budget. If the selected family is "
                "spheromak or uniform it is the same normalized geometry as "
                "that reference family, not a new topology."
            ),
            "uniform_reference": (
                "The uniform field is a useful exact reference but its spherical "
                "boundary is an observation boundary, not a closed magnetic "
                "flux surface."
            ),
            "quadrupole": (
                "The quadrupole is included in validation and budget checks as "
                "a local vacuum field; it is not an optimized reactor geometry."
            ),
            "caveat": (
                "Test-particle retention is not collective-plasma energy "
                "confinement or reactor viability."
            ),
        },
    }
