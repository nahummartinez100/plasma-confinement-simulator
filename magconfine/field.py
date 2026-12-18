"""Analytic force-free axisymmetric field in a spherical domain."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, isfinite, sin, sqrt


FIRST_J1_ZERO = 4.493409457909064


def _spherical_j0(x: float) -> float:
    if abs(x) < 1.0e-3:
        x2 = x * x
        return 1.0 - x2 / 6.0 + x2 * x2 / 120.0 - x2 * x2 * x2 / 5040.0
    return sin(x) / x


def _spherical_j1(x: float) -> float:
    if abs(x) < 1.0e-3:
        x2 = x * x
        return x * (
            1.0 / 3.0
            - x2 / 30.0
            + x2 * x2 / 840.0
            - x2 * x2 * x2 / 45360.0
        )
    return sin(x) / (x * x) - cos(x) / x


@dataclass(frozen=True)
class SpheromakField:
    """Force-free field with a spherical flux surface and no central object.

    The length and field units are arbitrary but internally consistent.
    """

    radius: float = 1.0
    central_field: float = 1.0

    def __post_init__(self) -> None:
        if not isfinite(self.radius) or self.radius <= 0.0:
            raise ValueError("radius must be finite and positive")
        if not isfinite(self.central_field) or self.central_field <= 0.0:
            raise ValueError("central_field must be finite and positive")

    @property
    def lam(self) -> float:
        return FIRST_J1_ZERO / self.radius

    @property
    def amplitude(self) -> float:
        return 1.5 * self.central_field / self.lam

    def spherical(self, r: float, theta: float) -> tuple[float, float, float]:
        """Return (Br, Btheta, Bphi) in spherical coordinates."""
        if not isfinite(r) or r < 0.0 or r > self.radius:
            raise ValueError("evaluation point must lie inside the sphere")
        if not isfinite(theta) or theta < 0.0 or theta > 3.141592653589793:
            raise ValueError("theta must be in [0, pi]")
        if r == 0.0:
            return (self.central_field * cos(theta), -self.central_field * sin(theta), 0.0)

        x = self.lam * r
        j1 = _spherical_j1(x)
        j0 = _spherical_j0(x)
        amplitude = self.amplitude
        br = 2.0 * amplitude * j1 / r * cos(theta)
        btheta = -amplitude * (self.lam * j0 - j1 / r) * sin(theta)
        bphi = amplitude * self.lam * j1 * sin(theta)
        return (br, btheta, bphi)

    def cartesian(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Return (Bx, By, Bz), using a regular limit on the symmetry axis."""
        if not all(isfinite(coordinate) for coordinate in (x, y, z)):
            raise ValueError("coordinates must be finite")
        r = sqrt(x * x + y * y + z * z)
        if r > self.radius:
            raise ValueError("evaluation point must lie inside the sphere")
        if r == 0.0:
            return (0.0, 0.0, self.central_field)

        rho = sqrt(x * x + y * y)
        cos_theta = z / r
        sin_theta = rho / r
        theta = atan2(rho, z)
        br, btheta, bphi = self.spherical(r, theta)

        if rho == 0.0:
            return (0.0, 0.0, br * cos_theta)

        cos_phi = x / rho
        sin_phi = y / rho
        bx = br * sin_theta * cos_phi + btheta * cos_theta * cos_phi - bphi * sin_phi
        by = br * sin_theta * sin_phi + btheta * cos_theta * sin_phi + bphi * cos_phi
        bz = br * cos_theta - btheta * sin_theta
        return (bx, by, bz)


@dataclass(frozen=True)
class UniformField:
    """Uniform reference field aligned with the z axis."""

    radius: float = 1.0
    central_field: float = 1.0

    def __post_init__(self) -> None:
        if not isfinite(self.radius) or self.radius <= 0.0:
            raise ValueError("radius must be finite and positive")
        if not isfinite(self.central_field) or self.central_field <= 0.0:
            raise ValueError("central_field must be finite and positive")

    @property
    def lam(self) -> float:
        return 0.0

    def cartesian(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        if not all(isfinite(coordinate) for coordinate in (x, y, z)):
            raise ValueError("coordinates must be finite")
        r = sqrt(x * x + y * y + z * z)
        if r > self.radius:
            raise ValueError("evaluation point must lie inside the study volume")
        return (0.0, 0.0, self.central_field)


@dataclass(frozen=True)
class QuadrupoleField:
    """Local axisymmetric vacuum quadrupole-field approximation.

    B = (gradient*x, gradient*y, -2*gradient*z).
    This linear vacuum solution has div(B)=0 and curl(B)=0. It is a local
    analytic model, not a coil design or MHD equilibrium.
    """

    radius: float = 1.0
    gradient: float = 1.0

    def __post_init__(self) -> None:
        if not isfinite(self.radius) or self.radius <= 0.0:
            raise ValueError("radius must be finite and positive")
        if not isfinite(self.gradient) or self.gradient <= 0.0:
            raise ValueError("gradient must be finite and positive")

    @property
    def lam(self) -> float:
        return 0.0

    def cartesian(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        if not all(isfinite(coordinate) for coordinate in (x, y, z)):
            raise ValueError("coordinates must be finite")
        r = sqrt(x * x + y * y + z * z)
        if r > self.radius:
            raise ValueError("evaluation point must lie inside the study volume")
        return (self.gradient * x, self.gradient * y, -2.0 * self.gradient * z)
