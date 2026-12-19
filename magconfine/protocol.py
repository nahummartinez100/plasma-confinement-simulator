"""Shared deterministic test-particle initial-condition protocol."""

from __future__ import annotations

import random
from math import cos, pi, sin, sqrt

from .particles import Particle


def make_particle_population(
    seed: int,
    count: int,
    *,
    radius: float,
    speed: float,
    charge_to_mass_magnitude: float,
) -> tuple[Particle, ...]:
    """Create reproducible volume-distributed starts with balanced charge."""
    if count < 1:
        raise ValueError("count must be at least one")
    if radius <= 0.0 or speed <= 0.0 or charge_to_mass_magnitude <= 0.0:
        raise ValueError("radius, speed, and |q/m| must be positive")
    rng = random.Random(seed)
    particles = []
    for index in range(count):
        radial = 0.8 * radius * rng.random() ** (1.0 / 3.0)
        cos_theta = rng.uniform(-1.0, 1.0)
        phi = rng.uniform(0.0, 2.0 * pi)
        sin_theta = sqrt(1.0 - cos_theta * cos_theta)
        position = (
            radial * sin_theta * cos(phi),
            radial * sin_theta * sin(phi),
            radial * cos_theta,
        )
        velocity_cos = rng.uniform(-1.0, 1.0)
        velocity_phi = rng.uniform(0.0, 2.0 * pi)
        velocity_sin = sqrt(1.0 - velocity_cos * velocity_cos)
        velocity = (
            speed * velocity_sin * cos(velocity_phi),
            speed * velocity_sin * sin(velocity_phi),
            speed * velocity_cos,
        )
        sign = -1.0 if index % 2 == 0 else 1.0
        particles.append(
            Particle(
                position=position,
                velocity=velocity,
                charge_to_mass=sign * charge_to_mass_magnitude,
                label=f"seed{seed}_particle{index:02d}_{sign:+.0f}",
            )
        )
    return tuple(particles)
