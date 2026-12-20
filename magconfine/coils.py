"""Exploratory vacuum fields from external polygonal filament coils.

Units absorb mu_0/(4*pi). Filaments are mathematical models, not coil designs.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, isfinite, pi, sin, sqrt


@dataclass(frozen=True)
class Coil:
    theta: float
    phi: float
    distance: float
    radius: float
    current: float

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.theta, self.phi, self.distance, self.radius, self.current)):
            raise ValueError("coil parameters must be finite")
        if not 1.15 <= self.distance <= 1.8 or not 0.6 <= self.radius <= 1.6:
            raise ValueError("coil lies outside geometric bounds")
        if abs(self.current) > 1.0:
            raise ValueError("relative current outside [-1, 1]")

    def vertices(self, segments: int) -> tuple[tuple[float, float, float], ...]:
        if segments < 8:
            raise ValueError("at least eight segments required")
        st, ct = sin(self.theta), cos(self.theta)
        sp, cp = sin(self.phi), cos(self.phi)
        normal = (st * cp, st * sp, ct)
        u = (ct * cp, ct * sp, -st)
        v = (-sp, cp, 0.0)
        return tuple(
            tuple(self.distance * normal[j] + self.radius * (
                cos(2 * pi * i / segments) * u[j] + sin(2 * pi * i / segments) * v[j]
            ) for j in range(3))
            for i in range(segments)
        )


class CoilField:
    """Exact finite-straight-wire field of closed polygonal filaments."""

    def __init__(self, coils: tuple[Coil, ...], segments: int = 16, scale: float = 1.0):
        if not coils or not isfinite(scale) or scale <= 0:
            raise ValueError("nonempty coils and finite positive scale required")
        self.coils, self.segments, self.scale = coils, segments, scale
        self.edges = []
        for coil in coils:
            vertices = coil.vertices(segments)
            for index in range(segments):
                self.edges.append((vertices[index], vertices[(index + 1) % segments], coil.current * scale))

    def cartesian(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        if not all(isfinite(q) for q in (x, y, z)):
            raise ValueError("field point must be finite")
        bx = by = bz = 0.0
        for a, b, current in self.edges:
            ax, ay, az = x-a[0], y-a[1], z-a[2]
            bx0, by0, bz0 = x-b[0], y-b[1], z-b[2]
            ra = sqrt(ax*ax + ay*ay + az*az)
            rb = sqrt(bx0*bx0 + by0*by0 + bz0*bz0)
            denom = ra * rb * (ra * rb + ax*bx0 + ay*by0 + az*bz0)
            if denom <= 1.0e-24:
                raise ValueError("field undefined on a filament")
            factor = current * (ra + rb) / denom
            bx += (ay*bz0 - az*by0) * factor
            by += (az*bx0 - ax*bz0) * factor
            bz += (ax*by0 - ay*bx0) * factor
        return (bx, by, bz)


def volume_rms(field: CoilField, resolution: int = 8) -> float:
    if resolution < 4:
        raise ValueError("resolution must be at least four")
    total = 0.0
    count = 0
    for i in range(resolution):
        for j in range(resolution):
            for k in range(resolution):
                point = tuple(-1 + (n + 0.5) * 2 / resolution for n in (i, j, k))
                if sum(x*x for x in point) >= 1:
                    continue
                field_value = field.cartesian(*point)
                total += sum(x*x for x in field_value)
                count += 1
    return sqrt(total / count)


def normalized_coil_field(coils: tuple[Coil, ...], segments: int = 16) -> CoilField:
    raw = CoilField(coils, segments)
    rms = volume_rms(raw)
    if rms < 1.0e-4:
        raise ValueError("near-zero field requires unbounded current to normalize")
    field = CoilField(coils, segments, 1.0 / rms)
    if max(abs(c.current * field.scale) for c in coils) > 20:
        raise ValueError("normalized current exceeds the dimensionless research limit")
    return field
