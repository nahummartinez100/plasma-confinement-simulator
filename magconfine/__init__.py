"""Analytic magnetic-field verification benchmark."""

from .field import SpheromakField
from .particles import Particle, ParticleResult, boris_step, simulate_particle

__all__ = [
    "SpheromakField",
    "Particle",
    "ParticleResult",
    "boris_step",
    "simulate_particle",
]
