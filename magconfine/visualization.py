"""Generate browser-ready field-line data from the analytic field model."""

from __future__ import annotations

import json
import math
from pathlib import Path

from .field import QuadrupoleField, SpheromakField, UniformField


def _unit_field(
    field: SpheromakField, point: tuple[float, float, float]
) -> tuple[float, float, float]:
    vector = field.cartesian(*point)
    magnitude = math.sqrt(sum(component * component for component in vector))
    if magnitude <= 1.0e-14:
        return (0.0, 0.0, 0.0)
    return tuple(component / magnitude for component in vector)


def _offset(
    point: tuple[float, float, float],
    vector: tuple[float, float, float],
    scale: float,
) -> tuple[float, float, float]:
    return tuple(value + scale * direction for value, direction in zip(point, vector))


def _project_inside_sphere(
    field: SpheromakField, point: tuple[float, float, float]
) -> tuple[float, float, float]:
    magnitude = math.sqrt(sum(value * value for value in point))
    if magnitude <= field.radius:
        return point
    return tuple(value * field.radius / magnitude for value in point)


def _rk4_step(
    field: SpheromakField, point: tuple[float, float, float], step: float
) -> tuple[float, float, float]:
    """Advance arc length along a field line using normalized B and RK4."""
    k1 = _unit_field(field, point)
    k2 = _unit_field(
        field, _project_inside_sphere(field, _offset(point, k1, step / 2.0))
    )
    k3 = _unit_field(
        field, _project_inside_sphere(field, _offset(point, k2, step / 2.0))
    )
    k4 = _unit_field(field, _project_inside_sphere(field, _offset(point, k3, step)))
    return tuple(
        value + step * (a + 2.0 * b + 2.0 * c + d) / 6.0
        for value, a, b, c, d in zip(point, k1, k2, k3, k4)
    )


def trace_field_line(
    field: SpheromakField,
    start: tuple[float, float, float],
    *,
    step_fraction: float = 0.025,
    max_steps: int = 700,
) -> list[list[float]]:
    """Trace one field line in both directions from a point inside the sphere."""
    if not 0.0 < step_fraction <= 0.1:
        raise ValueError("step_fraction must be in (0, 0.1]")
    if max_steps < 2:
        raise ValueError("max_steps must be at least 2")
    field.cartesian(*start)
    step = field.radius * step_fraction

    def trace(direction: float) -> list[tuple[float, float, float]]:
        points = [start]
        current = start
        for index in range(max_steps):
            next_point = _rk4_step(field, current, direction * step)
            radius = math.sqrt(sum(value * value for value in next_point))
            if radius > field.radius * (1.0 + 1.0e-7):
                break
            current = next_point
            points.append(current)
            if index > 20 and math.dist(current, start) < step * 0.9:
                break
        return points

    backward = trace(-1.0)
    forward = trace(1.0)
    joined = list(reversed(backward[1:])) + forward
    displayed = joined[::2]
    if displayed[-1] != joined[-1]:
        displayed.append(joined[-1])
    return [[component / field.radius for component in point] for point in displayed]


def build_visualization_data(field: SpheromakField | UniformField | QuadrupoleField) -> dict:
    """Create streamlines and vector samples, all evaluated from ``field``."""
    lines: list[list[list[float]]] = []
    vectors: list[dict[str, list[float]]] = []
    if isinstance(field, UniformField):
        for x in (-0.55, -0.18, 0.18, 0.55):
            for y in (-0.55, -0.18, 0.18, 0.55):
                if math.sqrt(x * x + y * y) < 0.95:
                    lines.append([[x, y, -0.85], [x, y, 0.85]])
        for radial_fraction in (0.18, 0.42, 0.68, 0.88):
            for theta in (0.45, 0.95, 1.55, 2.2, 2.7):
                for phi in (0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0):
                    radius = radial_fraction * field.radius
                    position = (
                        radius * math.sin(theta) * math.cos(phi),
                        radius * math.sin(theta) * math.sin(phi),
                        radius * math.cos(theta),
                    )
                    vectors.append({
                        "position": [value / field.radius for value in position],
                        "direction": [0.0, 0.0, 1.0],
                    })
    elif isinstance(field, QuadrupoleField):
        for theta in (0.45, 0.9, 1.35, 1.8, 2.25, 2.7):
            for phi in (0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0):
                radius = 0.54 * field.radius
                start = (
                    radius * math.sin(theta) * math.cos(phi),
                    radius * math.sin(theta) * math.sin(phi),
                    radius * math.cos(theta),
                )
                lines.append(trace_field_line(field, start))
        for radial_fraction in (0.18, 0.42, 0.68, 0.88):
            for theta in (0.45, 0.95, 1.55, 2.2, 2.7):
                for phi in (0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0):
                    radius = radial_fraction * field.radius
                    position = (
                        radius * math.sin(theta) * math.cos(phi),
                        radius * math.sin(theta) * math.sin(phi),
                        radius * math.cos(theta),
                    )
                    vectors.append({
                        "position": [value / field.radius for value in position],
                        "direction": list(_unit_field(field, position)),
                    })
    else:
        for theta in (0.45, 0.9, 1.35, 1.8, 2.25, 2.7):
            for phi in (0.0, math.pi / 4.0, math.pi / 2.0, 3.0 * math.pi / 4.0):
                radius = 0.54 * field.radius
                start = (
                    radius * math.sin(theta) * math.cos(phi),
                    radius * math.sin(theta) * math.sin(phi),
                    radius * math.cos(theta),
                )
                lines.append(trace_field_line(field, start))

        for radial_fraction in (0.18, 0.42, 0.68, 0.88):
            for theta in (0.45, 0.95, 1.55, 2.2, 2.7):
                for phi in (0.0, math.pi / 2.0, math.pi, 3.0 * math.pi / 2.0):
                    radius = radial_fraction * field.radius
                    position = (
                        radius * math.sin(theta) * math.cos(phi),
                        radius * math.sin(theta) * math.sin(phi),
                        radius * math.cos(theta),
                    )
                    vectors.append(
                        {
                            "position": [value / field.radius for value in position],
                            "direction": list(_unit_field(field, position)),
                        }
                    )

    return {
        "model": (
            "uniform z-directed reference magnetic field"
            if isinstance(field, UniformField)
            else "local axisymmetric vacuum quadrupole field"
            if isinstance(field, QuadrupoleField)
            else "analytic force-free axisymmetric spherical magnetic field"
        ),
        "kind": (
            "uniform"
            if isinstance(field, UniformField)
            else "quadrupole"
            if isinstance(field, QuadrupoleField)
            else "spheromak"
        ),
        "radius": field.radius,
        "central_field": field.central_field,
        "lambda": field.lam,
        "normalization": "position coordinates are divided by sphere radius",
        "display_sampling": "every second RK4 integration point, plus the final point",
        "lines": lines,
        "vectors": vectors,
        "particle_defaults": {
            "speed": 0.35,
            "charge_to_mass": 2.0,
            "dt": 0.004,
            "steps_per_frame": 4,
        },
        "caveat": (
            "Field lines are numerical integrations of the computed static B field; "
            "they are not particle or plasma trajectories."
        ),
    }


def write_visualization(output: Path, field: SpheromakField) -> None:
    """Write a self-contained HTML viewer with data computed by the model."""
    from .viewer_template import HTML_TEMPLATE

    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(build_visualization_data(field), separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__FIELD_DATA__", payload)
    output.write_text(html, encoding="utf-8")
