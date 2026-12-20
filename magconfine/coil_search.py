"""Small bounded evolutionary feasibility experiment; no reactor claims."""
from __future__ import annotations

import random
import time
from dataclasses import asdict
from math import pi, sin

from .coils import Coil, CoilField, normalized_coil_field, volume_rms
from .comparison import normalized_field
from .experiment import summarize_experiment
from .field import UniformField
from .particles import simulate_particle
from .protocol import make_particle_population


def random_coil(rng: random.Random) -> Coil:
    return Coil(rng.uniform(0, pi), rng.uniform(0, 2*pi), rng.uniform(1.15, 1.8),
                rng.uniform(0.6, 1.6), rng.uniform(-1, 1))


def mutate(coils: tuple[Coil, ...], rng: random.Random) -> tuple[Coil, ...]:
    result = list(coils)
    index = rng.randrange(len(result))
    c = result[index]
    bound = lambda x, lo, hi: min(hi, max(lo, x))
    result[index] = Coil(
        bound(c.theta + rng.gauss(0, 0.35), 0, pi),
        (c.phi + rng.gauss(0, 0.35)) % (2*pi),
        bound(c.distance + rng.gauss(0, 0.12), 1.15, 1.8),
        bound(c.radius + rng.gauss(0, 0.2), 0.6, 1.6),
        bound(c.current + rng.gauss(0, 0.25), -1, 1),
    )
    return tuple(result)


def evaluate_field(field, seed: int, count: int, dt: float, horizon: float = 4.0) -> dict:
    if abs(round(horizon / dt) * dt - horizon) > 1e-10:
        raise ValueError("time step must divide horizon")
    particles = make_particle_population(seed, count, radius=1.0, speed=0.35, charge_to_mass_magnitude=2.0)
    results = tuple(simulate_particle(p, field.cartesian, dt, round(horizon/dt), 1.0) for p in particles)
    metrics = asdict(summarize_experiment(results, dt))
    residence = sum(r.departure_time if r.departed else horizon for r in results) / (count*horizon)
    return {"metrics": metrics, "mean_residence_fraction": residence,
            "retained": sum(not r.departed for r in results)}


def search(*, seed: int = 2027, population_size: int = 10, generations: int = 10) -> dict:
    if population_size < 2 or generations < 1:
        raise ValueError("need at least two individuals and one generation")
    rng = random.Random(seed)
    started = time.perf_counter()
    records, history = [], []

    def assess(coils: tuple[Coil, ...], generation: int, parents: list[int]) -> dict:
        index = len(records)
        row = {"id": index, "generation": generation, "parents": parents,
               "coils": [asdict(c) for c in coils], "status": "evaluated"}
        try:
            field = normalized_coil_field(coils)
        except ValueError as exc:
            row["status"] = "invalid"
            row["error"] = str(exc)
        else:
            measure = evaluate_field(field, 2026, 24, 0.02)
            row.update(measure)
            row["score"] = 0.65 * measure["metrics"]["retained_fraction"] + 0.25 * measure["mean_residence_fraction"]
            row["current_scale"] = field.scale
            row["max_abs_current"] = max(abs(c.current * field.scale) for c in coils)
            row["total_filament_length"] = sum(2 * field.segments * c.radius * sin(pi / field.segments) for c in coils)
        records.append(row)
        return row

    population = [assess(tuple(random_coil(rng) for _ in range(3)), 0, []) for _ in range(population_size)]
    initial_valid = [row for row in population if row["status"] == "evaluated"]
    if initial_valid:
        initial_best = max(initial_valid, key=lambda row: row["score"])
        history.append({"generation": 0, "best_id": initial_best["id"], "best_score": initial_best["score"]})
    for generation in range(1, generations + 1):
        survivors = [row for row in population if row["status"] == "evaluated"]
        if not survivors:
            break
        survivors.sort(key=lambda row: row["score"], reverse=True)
        next_population = survivors[:1]
        while len(next_population) < population_size:
            parent_a, parent_b = rng.choice(survivors), rng.choice(survivors)
            a, b = parent_a["coils"], parent_b["coils"]
            child = tuple(Coil(**(a[i] if rng.random() < 0.5 else b[i])) for i in range(3))
            next_population.append(assess(mutate(child, rng), generation, [parent_a["id"], parent_b["id"]]))
        population = next_population
        valid = [row for row in population if row["status"] == "evaluated"]
        if valid:
            best = max(valid, key=lambda row: row["score"])
            history.append({"generation": generation, "best_id": best["id"], "best_score": best["score"]})
    valid = [row for row in population if row["status"] == "evaluated"]
    if not valid:
        raise ValueError("no valid candidates survived")
    best = max(valid, key=lambda row: row["score"])
    kept = {row["id"] for row in population}
    for row in records:
        row["final_population"] = row["id"] in kept

    coils = tuple(Coil(**item) for item in best["coils"])
    field16 = normalized_coil_field(coils, 16)
    field32 = normalized_coil_field(coils, 32)
    max_div = max_curl = max_field = 0.0
    for point in ((0.0, 0.0, 0.0), (0.4, 0.1, -0.2), (-0.3, 0.2, 0.4)):
        h = 1e-5
        derivatives = []
        for axis in range(3):
            plus, minus = list(point), list(point)
            plus[axis] += h
            minus[axis] -= h
            bp, bm = field32.cartesian(*plus), field32.cartesian(*minus)
            derivatives.append(tuple((a-b)/(2*h) for a, b in zip(bp, bm)))
        div = sum(derivatives[i][i] for i in range(3))
        curl = (derivatives[1][2]-derivatives[2][1], derivatives[2][0]-derivatives[0][2], derivatives[0][1]-derivatives[1][0])
        max_div = max(max_div, abs(div))
        max_curl = max(max_curl, sum(x*x for x in curl)**0.5)
        max_field = max(max_field, sum(x*x for x in field32.cartesian(*point))**0.5)
    validations = []
    for seed_test in (11, 22, 33):
        for dt in (0.02, 0.01):
            for name, field in (("coil_16", field16), ("coil_32", field32),
                                ("uniform", UniformField(1.0, 1.0)), ("spheromak", normalized_field("spheromak"))):
                validations.append({"configuration": name, "seed": seed_test, "dt": dt,
                                    **evaluate_field(field, seed_test, 24, dt)})
    checks = {
        "rms_16_segments_grid8": volume_rms(field16, 8),
        "rms_16_segments_grid12": volume_rms(field16, 12),
        "rms_32_segments_grid8": volume_rms(field32, 8),
        "rms_32_segments_grid12": volume_rms(field32, 12),
        "sample_field_difference_16_vs_32": max(
            sum((a-b)**2 for a, b in zip(field16.cartesian(*p), field32.cartesian(*p)))**0.5
            for p in ((0, 0, 0), (0.4, 0.1, -0.2), (-0.3, 0.2, 0.4))
        ),
        "max_abs_divergence_three_points": max_div,
        "max_curl_magnitude_three_points": max_curl,
        "max_field_three_points": max_field,
    }
    return {"schema_version": 1, "protocol": {"seed": seed, "population_size": population_size,
            "generations": generations, "coils_per_design": 3, "segments_training": 16,
            "segments_validation": 32, "domain_radius": 1.0, "target_volume_rms": 1.0,
            "training_seed": 2026, "particles": 24, "horizon": 4.0, "dt": 0.02,
            "particle_speed": 0.35, "charge_to_mass_magnitude": 2.0,
            "position_sampling_radius": 0.8, "field_normalization_grid": 8,
            "coil_plane_distance_bounds": [1.15, 1.8], "coil_radius_bounds": [0.6, 1.6],
            "relative_current_bounds": [-1.0, 1.0], "max_normalized_current": 20.0,
            "objective": "0.65 * retention + 0.25 * censored_mean_residence_fraction",
            "integrator": "synchronous midpoint-predicted Boris with interpolated boundary crossing",
            "validation_seeds": [11, 22, 33], "validation_dt": [0.02, 0.01]},
            "evaluations": records, "history": history, "best_id": best["id"],
            "checks": checks, "validation": validations, "wall_seconds": time.perf_counter()-started}
