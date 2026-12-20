"""Optional adapter for comparing polygonal coils with SIMSOPT Biot-Savart.

SIMSOPT remains an optional external dependency; nothing is imported until a
bridge function is called.
"""

from __future__ import annotations

from math import cos, sin, sqrt

from .coils import Coil, CoilField


def _simsopt_modules():
    try:
        import numpy as np
        from simsopt.field.biotsavart import BiotSavart
        from simsopt.field.coil import Coil as SimsoptCoil, Current
        from simsopt.geo.curvexyzfourier import CurveXYZFourier
    except ImportError as exc:
        raise RuntimeError(
            "SIMSOPT integration requires its optional dependencies "
            "(SIMSOPT 1.11.x, NumPy, JAX/JAXlib, SciPy, C++ build toolchain)."
        ) from exc
    return np, BiotSavart, SimsoptCoil, Current, CurveXYZFourier


def build_simsopt_field(
    coils: tuple[Coil, ...],
    *,
    current_scale: float = 1.0,
    quadrature_points: int = 128,
):
    """Represent planar circular model coils exactly with order-1 Fourier curves."""
    if not coils or quadrature_points < 16:
        raise ValueError("nonempty coils and at least 16 quadrature points required")
    np, BiotSavart, SimsoptCoil, Current, CurveXYZFourier = _simsopt_modules()
    result = []
    for coil in coils:
        st, ct = sin(coil.theta), cos(coil.theta)
        sp, cp = sin(coil.phi), cos(coil.phi)
        normal = (st * cp, st * sp, ct)
        cosine = (ct * cp, ct * sp, -st)
        sine = (-sp, cp, 0.0)
        coefficients = []
        for axis in range(3):
            coefficients.extend((
                coil.distance * normal[axis],
                coil.radius * sine[axis],
                coil.radius * cosine[axis],
            ))
        curve = CurveXYZFourier(quadrature_points, 1)
        curve.set_dofs(np.asarray(coefficients, dtype=float))
        current = Current(coil.current * current_scale)
        result.append(SimsoptCoil(curve, current))
    return result, BiotSavart(result)


def compare_coil_fields(
    coils: tuple[Coil, ...],
    points: tuple[tuple[float, float, float], ...],
    *,
    segments: int = 32,
    quadrature_points: int = 128,
    current_scale: float = 1.0,
) -> dict:
    """Compare equal-RMS fields; return errors relative to SIMSOPT."""
    if not points or any(sqrt(sum(x * x for x in p)) >= 1.0 for p in points):
        raise ValueError("comparison points must be nonempty and inside unit sphere")
    np, _, _, _, _ = _simsopt_modules()
    own = CoilField(coils, segments=segments, scale=current_scale)
    sample_points = np.ascontiguousarray(points, dtype=float)
    own_values = np.asarray([own.cartesian(*point) for point in points])
    _, simsopt_field = build_simsopt_field(
        coils, current_scale=current_scale, quadrature_points=quadrature_points
    )
    simsopt_field.set_points(sample_points)
    library_values = np.asarray(simsopt_field.B())
    own_rms = float(np.sqrt(np.mean(np.sum(own_values**2, axis=1))))
    library_rms = float(np.sqrt(np.mean(np.sum(library_values**2, axis=1))))
    if own_rms <= 0.0 or library_rms <= 0.0:
        raise ValueError("cannot normalize a zero magnetic field")
    own_normalized = own_values / own_rms
    library_normalized = library_values / library_rms
    difference = own_normalized - library_normalized
    return {
        "points": len(points),
        "polygon_segments": segments,
        "simsopt_curve_quadrature_points": quadrature_points,
        "own_raw_rms": own_rms,
        "simsopt_raw_rms": library_rms,
        "relative_rms_vector_error": float(
            np.sqrt(np.mean(np.sum(difference**2, axis=1)))
        ),
        "max_normalized_vector_error": float(
            np.max(np.sqrt(np.sum(difference**2, axis=1)))
        ),
        "comparison": "each engine normalized to unit RMS at the same sample points",
    }
