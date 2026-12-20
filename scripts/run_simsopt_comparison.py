"""Compare saved coil geometry with SIMSOPT when its optional runtime exists."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from magconfine.coils import Coil
from magconfine.simsopt_bridge import compare_coil_fields


def main() -> int:
    saved = ROOT / "results" / "coil_search.json"
    if not saved.exists():
        raise FileNotFoundError("Run scripts/run_coil_search.py first")
    data = json.loads(saved.read_text(encoding="utf-8"))
    candidate = data["evaluations"][data["best_id"]]
    coils = tuple(Coil(**record) for record in candidate["coils"])
    points = tuple(
        (x, y, z)
        for x, y, z in (
            (0.0, 0.0, 0.0), (0.2, 0.1, 0.1), (-0.3, 0.1, 0.2),
            (0.1, -0.4, 0.2), (-0.2, -0.2, -0.3), (0.35, 0.2, -0.1),
        )
    )
    try:
        result = compare_coil_fields(
            coils, points, segments=32, quadrature_points=256,
            current_scale=candidate["current_scale"],
        )
    except RuntimeError as exc:
        print(f"SIMSOPT comparison not executed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
