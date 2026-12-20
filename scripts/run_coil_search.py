"""Run the small reproducible external-filament research prototype."""
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from magconfine import __version__
from magconfine.coil_search import search

if __name__ == "__main__":
    data = search()
    data["run_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data["simulator_version"] = __version__
    data["environment"] = {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()}
    path = ROOT / "results" / "coil_search.json"
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"evaluations": len(data["evaluations"]), "best_id": data["best_id"],
                      "checks": data["checks"], "seconds": data["wall_seconds"]}, indent=2))
