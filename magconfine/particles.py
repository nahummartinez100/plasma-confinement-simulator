"""Charged-particle integration and Lorentz-force validation utilities."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Callable


Vector3 = tuple[float, float, float]
Field3 = Callable[[float, float, float], Vector3]


@dataclass(frozen=True)
class Particle:
    position: Vector3
    velocity: Vector3
    charge_to_mass: float
    label: str = "particle"


@dataclass(frozen=True)
class ParticleResult:
    particle: Particle
    trajectory: tuple[Vector3, ...]
    departed: bool
    departure_step: int | None
    departure_time: float | None
    kinetic_energy_initial: float
    kinetic_energy_final: float


def _cross(a: Vector3, b: Vector3) -> Vector3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _add_scaled(a: Vector3, b: Vector3, scale: float) -> Vector3:
    return tuple(a[index] + scale * b[index] for index in range(3))


def boris_step(
    position: Vector3,
    velocity: Vector3,
    charge_to_mass: float,
    dt: float,
    magnetic_field: Field3,
    electric_field: Vector3 | None = None,
    *,
    field_domain_radius: float | None = None,
) -> tuple[Vector3, Vector3]:
    """Advance synchronous position/velocity using a predicted midpoint field."""
    if not isfinite(dt) or dt <= 0.0:
        raise ValueError("dt must be finite and positive")
    if not all(isfinite(value) for value in position + velocity):
        raise ValueError("position and velocity must be finite")
    if not isfinite(charge_to_mass):
        raise ValueError("charge_to_mass must be finite")

    electric = electric_field or (0.0, 0.0, 0.0)
    if not all(isfinite(value) for value in electric):
        raise ValueError("electric_field must be finite")

    if field_domain_radius is not None and (
        not isfinite(field_domain_radius) or field_domain_radius <= 0.0
    ):
        raise ValueError("field_domain_radius must be finite and positive")
    midpoint = _add_scaled(position, velocity, 0.5 * dt)
    if field_domain_radius is not None and speed(midpoint) >= field_domain_radius:
        # A crossing step may predict outside the field's defined domain.
        midpoint = tuple(
            value * (field_domain_radius * (1.0 - 1.0e-12) / speed(midpoint))
            for value in midpoint
        )
    b = magnetic_field(*midpoint)
    if not all(isfinite(value) for value in b):
        raise ValueError("magnetic_field must return finite values")

    half_dt = 0.5 * dt
    qmdt = charge_to_mass * half_dt
    v_minus = _add_scaled(velocity, electric, qmdt)

    t = tuple(qmdt * component for component in b)
    t_squared = sum(component * component for component in t)
    s = tuple(2.0 * component / (1.0 + t_squared) for component in t)

    v_prime = tuple(
        v_minus[index] + _cross(v_minus, t)[index] for index in range(3)
    )
    v_plus = tuple(
        v_minus[index] + _cross(v_prime, s)[index] for index in range(3)
    )
    v_new = _add_scaled(v_plus, electric, qmdt)
    centered_velocity = tuple(
        0.5 * (velocity[index] + v_new[index]) for index in range(3)
    )
    r_new = _add_scaled(position, centered_velocity, dt)
    return r_new, v_new


def speed(vector: Vector3) -> float:
    return sqrt(sum(component * component for component in vector))


def simulate_particle(
    particle: Particle,
    magnetic_field: Field3,
    dt: float,
    max_steps: int,
    radius: float,
    electric_field: Vector3 | None = None,
) -> ParticleResult:
    """Integrate one particle and stop at the first crossing of the sphere."""
    if not isfinite(radius) or radius <= 0.0:
        raise ValueError("radius must be finite and positive")
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    if not isfinite(dt) or dt <= 0.0:
        raise ValueError("dt must be finite and positive")

    position = particle.position
    velocity = particle.velocity
    if speed(position) >= radius:
        raise ValueError("particle must start strictly inside the study volume")
    trajectory = [position]
    departure_step = None
    departure_time = None
    speed_initial = speed(velocity)

    for step in range(1, max_steps + 1):
        previous_position = position
        position, velocity = boris_step(
            position,
            velocity,
            particle.charge_to_mass,
            dt,
            magnetic_field,
            electric_field,
            field_domain_radius=radius,
        )
        if speed(position) > radius:
            displacement = tuple(
                position[index] - previous_position[index] for index in range(3)
            )
            a = sum(value * value for value in displacement)
            b = 2.0 * sum(
                previous_position[index] * displacement[index] for index in range(3)
            )
            c = sum(value * value for value in previous_position) - radius * radius
            discriminant = max(0.0, b * b - 4.0 * a * c)
            fraction = (-b + sqrt(discriminant)) / (2.0 * a)
            position = _add_scaled(previous_position, displacement, fraction)
            trajectory.append(position)
            departure_step = step
            departure_time = (step - 1 + fraction) * dt
            break
        trajectory.append(position)

    return ParticleResult(
        particle=particle,
        trajectory=tuple(trajectory),
        departed=departure_step is not None,
        departure_step=departure_step,
        departure_time=departure_time,
        kinetic_energy_initial=0.5 * speed_initial * speed_initial,
        kinetic_energy_final=0.5 * speed(velocity) * speed(velocity),
    )

