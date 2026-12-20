"""Generate the mobile-friendly evolutionary dashboard for static hosting."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from magconfine import __version__
from magconfine.evolution_viewer_template import EVOLUTION_VIEWER


def main() -> None:
    source = ROOT / "results" / "coil_search.json"
    if not source.exists():
        raise FileNotFoundError("Run scripts/run_coil_search.py first")
    data = json.loads(source.read_text(encoding="utf-8"))
    data["simulator_version"] = __version__
    target = ROOT / "docs" / "research" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        EVOLUTION_VIEWER.replace(
            "__RESULTS__", json.dumps(data, separators=(",", ":"), allow_nan=False)
        ),
        encoding="utf-8",
    )
    (target.parent / "report.md").write_text(
        (ROOT / "COIL_RESEARCH.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    print(f"Generated {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
