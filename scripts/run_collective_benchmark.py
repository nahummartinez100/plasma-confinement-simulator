"""Generate the reproducible analytic collective-MHD benchmark data."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from magconfine.collective import benchmark_data


def main() -> None:
    data = benchmark_data()
    data["run_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    target = ROOT / "results" / "collective_harris_sheet.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(target.relative_to(ROOT)),
        "model": data["model"],
        "samples": len(data["profile"]),
        "validation": data["validation"],
    }, indent=2))


if __name__ == "__main__":
    main()
