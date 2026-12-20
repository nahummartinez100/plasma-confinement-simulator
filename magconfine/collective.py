"""Analytic one-dimensional static MHD Harris current-sheet benchmark.

All quantities use a self-consistent normalized unit system by default.
This is a planar equilibrium benchmark, not a closed confinement geometry.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, tanh


@dataclass(frozen=True)
class HarrisSheet:
    """Isothermal pressure-balanced current sheet with a reversing field."""

    half_width: float = 1.0
    field_scale: float = 1.0
    mu0: float = 1.0
    thermal_energy: float = 1.0

    def __post_init__(self) -> None:
        for name, value in (
            ("half_width", self.half_width),
            ("field_scale", self.field_scale),
            ("mu0", self.mu0),
            ("thermal_energy", self.thermal_energy),
        ):
            if not isfinite(value) or value <= 0.0:
                raise ValueError(f"{name} must be finite and positive")

    def _sech_squared(self, x: float) -> float:
        u = abs(x / self.half_width)
        e = exp(-u)
        ratio = 2.0 * e / (1.0 + e * e)
        return ratio * ratio

    def field(self, x: float) -> tuple[float, float, float]:
        """Return B=(0, By(x), 0)."""
        if not isfinite(x):
            raise ValueError("x must be finite")
        return (0.0, self.field_scale * tanh(x / self.half_width), 0.0)

    def pressure(self, x: float) -> float:
        """Thermal pressure p(x), fixed by total-pressure balance."""
        if not isfinite(x):
            raise ValueError("x must be finite")
        p0 = self.field_scale**2 / (2.0 * self.mu0)
        return p0 * self._sech_squared(x)

    def density(self, x: float) -> float:
        """Number density under the isothermal closure p=n*kT."""
        return self.pressure(x) / self.thermal_energy

    def current(self, x: float) -> tuple[float, float, float]:
        """Return J=(0, 0, (curl B)_z/mu0) from Ampere's law."""
        if not isfinite(x):
            raise ValueError("x must be finite")
        jz = (
            self.field_scale
            / (self.mu0 * self.half_width)
            * self._sech_squared(x)
        )
        return (0.0, 0.0, jz)

    def pressure_gradient_x(self, x: float) -> float:
        """Analytic dp/dx."""
        return (
            -self.field_scale**2
            / (self.mu0 * self.half_width)
            * self._sech_squared(x)
            * tanh(x / self.half_width)
        )

    def force_balance_residual_x(self, x: float) -> float:
        """Return (grad(p) - J x B)_x; the analytic solution is zero."""
        by = self.field(x)[1]
        jz = self.current(x)[2]
        j_cross_b_x = -jz * by
        return self.pressure_gradient_x(x) - j_cross_b_x

    def total_pressure(self, x: float) -> float:
        """Return p + |B|^2/(2 mu0), constant for this equilibrium."""
        by = self.field(x)[1]
        return self.pressure(x) + by * by / (2.0 * self.mu0)


def central_difference(function, x: float, step: float) -> float:
    """Second-order centered derivative for validation at interior points."""
    if not isfinite(x) or not isfinite(step) or step <= 0.0:
        raise ValueError("x must be finite and step must be finite and positive")
    return (function(x + step) - function(x - step)) / (2.0 * step)


def benchmark_data(
    model: HarrisSheet | None = None,
    *,
    samples: int = 161,
    extent_half_widths: float = 4.0,
) -> dict:
    """Compute reproducible profile and equation-residual data."""
    if samples < 3 or not isfinite(extent_half_widths) or extent_half_widths <= 0.0:
        raise ValueError("samples must be >=3 and extent must be finite and positive")
    model = model or HarrisSheet()
    extent = extent_half_widths * model.half_width
    xs = [
        -extent + 2.0 * extent * i / (samples - 1)
        for i in range(samples)
    ]
    profile = []
    for x in xs:
        profile.append({
            "x": x,
            "b_y": model.field(x)[1],
            "pressure": model.pressure(x),
            "density": model.density(x),
            "current_z": model.current(x)[2],
            "total_pressure": model.total_pressure(x),
        })
    interior = [
        model.half_width * (-3.0 + 6.0 * i / 60.0)
        for i in range(1, 60)
    ]
    h_coarse = model.half_width * 1.0e-2
    h_fine = h_coarse / 2.0
    coarse_force_errors = [
        central_difference(model.pressure, x, h_coarse)
        - (-model.current(x)[2] * model.field(x)[1])
        for x in interior
    ]
    fine_force_errors = [
        central_difference(model.pressure, x, h_fine)
        - (-model.current(x)[2] * model.field(x)[1])
        for x in interior
    ]
    coarse_ampere_errors = [
        central_difference(lambda q: model.field(q)[1], x, h_coarse)
        - model.mu0 * model.current(x)[2]
        for x in interior
    ]
    fine_ampere_errors = [
        central_difference(lambda q: model.field(q)[1], x, h_fine)
        - model.mu0 * model.current(x)[2]
        for x in interior
    ]
    absmax = lambda values: max(abs(value) for value in values)
    return {
        "schema_version": 1,
        "model": "static_1d_isothermal_harris_current_sheet",
        "status": "analytical MHD equilibrium benchmark; not a time-dependent simulation",
        "units": "normalized; mu0=1 and k_B*T=1 unless overridden",
        "parameters": {
            "half_width": model.half_width,
            "field_scale": model.field_scale,
            "mu0": model.mu0,
            "thermal_energy_kbt": model.thermal_energy,
            "samples": samples,
            "extent_half_widths": extent_half_widths,
        },
        "assumptions": [
            "one-dimensional dependence on x; translational symmetry in y and z",
            "static, zero-flow, single-fluid ideal-MHD force balance",
            "isothermal closure p=n*k_B*T with constant temperature",
            "no gravity, viscosity, resistivity, transport, or external coils",
        ],
        "equations": {
            "magnetic_field": "B=(0,B0*tanh(x/a),0)",
            "pressure": "p=B0^2/(2*mu0)*sech(x/a)^2",
            "current": "J=(0,0,B0/(mu0*a)*sech(x/a)^2)",
            "force_balance": "grad(p)=J cross B",
            "maxwell": "div(B)=0; mu0*J=curl(B)",
        },
        "validation": {
            "max_analytic_force_balance_residual": absmax(
                [model.force_balance_residual_x(x) for x in interior]
            ),
            "max_total_pressure_deviation": absmax(
                [
                    model.total_pressure(x) - model.total_pressure(0.0)
                    for x in xs
                ]
            ),
            "maxwell_divergence_B": 0.0,
            "max_analytic_ampere_residual": 0.0,
            "finite_difference_force_residual_h": absmax(coarse_force_errors),
            "finite_difference_force_residual_h_over_2": absmax(fine_force_errors),
            "finite_difference_ampere_residual_h": absmax(coarse_ampere_errors),
            "finite_difference_ampere_residual_h_over_2": absmax(fine_ampere_errors),
            "finite_difference_step_ratio": 2.0,
        },
        "profile": profile,
        "interpretation": (
            "The field reverses across a planar current sheet; pressure and density "
            "peak where the magnetic field vanishes. This validates local static "
            "force balance only and has no closed 3D confinement surfaces."
        ),
    }
