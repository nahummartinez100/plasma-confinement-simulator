"""Generate a small CSV sample of the analytic benchmark field."""

from __future__ import annotations

import argparse
import csv
import json
from math import pi, sin, cos
from pathlib import Path

from .field import SpheromakField
from .visualization import write_visualization
from .particle_viewer_template import HTML_TEMPLATE
from .visualization import build_visualization_data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius", type=float, default=1.0, help="sphere radius (arbitrary length unit)")
    parser.add_argument("--b0", type=float, default=1.0, help="central field (arbitrary field unit)")
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument(
        "--no-viewer", action="store_true", help="skip generating the interactive HTML viewer"
    )
    args = parser.parse_args()

    field = SpheromakField(radius=args.radius, central_field=args.b0)
    args.output.mkdir(parents=True, exist_ok=True)
    samples_path = args.output / "field_samples.csv"
    summary_path = args.output / "summary.json"

    with samples_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["r_over_a", "theta_rad", "x", "y", "z", "Bx", "By", "Bz"])
        for ir in range(1, 11):
            r = field.radius * ir / 10.0
            for itheta in range(13):
                theta = pi * itheta / 12.0
                x = r * sin(theta)
                z = r * cos(theta)
                bx, by, bz = field.cartesian(x, 0.0, z)
                writer.writerow(
                    [r / field.radius, theta, x, 0.0, z, bx, by, bz]
                )

    summary = {
        "model": "analytic axisymmetric force-free spherical field",
        "equations": ["div(B) = 0", "curl(B) = lambda B", "J cross B = 0"],
        "radius": field.radius,
        "central_field": field.central_field,
        "lambda": field.lam,
        "first_positive_zero_of_spherical_j1": 4.493409457909064,
        "boundary_condition": "B dot n = 0 at r = radius",
        "interpretation": "verification benchmark; not a plasma transport or stability simulation",
        "samples": str(samples_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    outputs = [samples_path, summary_path]
    if not args.no_viewer:
        viewer_path = args.output / "index.html"
        write_visualization(viewer_path, field)
        payload = json.dumps(build_visualization_data(field), separators=(",", ":"))
        viewer_path.write_text(
            HTML_TEMPLATE.replace("__FIELD_DATA__", payload),
            encoding="utf-8",
        )
        outputs.append(viewer_path)
    print("Wrote " + ", ".join(str(path) for path in outputs))


if __name__ == "__main__":
    main()
