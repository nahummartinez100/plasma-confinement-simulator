"""Build the static GitHub Pages simulator from the checked-in model."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from magconfine.field import SpheromakField
from magconfine.optimizer import differential_evolution
from magconfine.particle_viewer_template import HTML_TEMPLATE
from magconfine.visualization import build_visualization_data


def main() -> None:
    target = PROJECT_ROOT / "docs" / "simulator" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(
        build_visualization_data(SpheromakField()),
        separators=(",", ":"),
    )
    saved_results = PROJECT_ROOT / "docs" / "optimization.json"
    optimization = (
        json.loads(saved_results.read_text(encoding="utf-8"))
        if saved_results.exists()
        else differential_evolution(seed=2026, population_size=12, generations=8)
    )
    target.write_text(
        HTML_TEMPLATE.replace("__FIELD_DATA__", data).replace(
            "__OPTIMIZATION_DATA__",
            json.dumps(optimization, separators=(",", ":")),
        ),
        encoding="utf-8",
    )
    print(f"Generated {target.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
