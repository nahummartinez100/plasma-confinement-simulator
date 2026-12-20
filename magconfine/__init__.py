"""Analytic magnetic-field verification benchmark."""

__version__ = "0.2.0-dev"

from .field import QuadrupoleField, SpheromakField, UniformField
from .collective import HarrisSheet
from .particles import Particle, ParticleResult, boris_step, simulate_particle

__all__ = [
    "HarrisSheet",
    "SpheromakField",
    "UniformField",
    "QuadrupoleField",
    "Particle",
    "ParticleResult",
    "boris_step",
    "simulate_particle",
]
