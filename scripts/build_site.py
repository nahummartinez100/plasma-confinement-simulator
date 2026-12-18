"""Build the static GitHub Pages simulator from the checked-in model."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from magconfine.field import SpheromakField
from magconfine.particle_viewer_template import HTML_TEMPLATE
from magconfine.visualization import build_visualization_data


def main() -> None:
    target = PROJECT_ROOT / "docs" / "simulator" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(
        build_visualization_data(SpheromakField()),
        separators=(",", ":"),
    )
    target.write_text(
        HTML_TEMPLATE.replace("__FIELD_DATA__", data),
        encoding="utf-8",
    )
    print(f"Generated {target.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
