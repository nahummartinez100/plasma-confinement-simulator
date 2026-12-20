"""Build a static experiment registry and downloadable archival copies."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from magconfine import __version__


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    destination = ROOT / "docs" / "research"
    data_dir = destination / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    coil_path = ROOT / "results" / "coil_search.json"
    comparison_path = ROOT / "results" / "equal_budget_comparison.json"
    optimization_path = ROOT / "results" / "optimization.json"
    coil = json.loads(coil_path.read_text(encoding="utf-8"))
    comparison = json.loads(comparison_path.read_text(encoding="utf-8"))
    optimization = json.loads(optimization_path.read_text(encoding="utf-8"))
    artifacts = {}
    for source in (coil_path, comparison_path, optimization_path):
        target = data_dir / source.name
        shutil.copyfile(source, target)
        artifacts[source.name] = {"url": f"data/{source.name}", "sha256": digest(source)}

    best = coil["evaluations"][coil["best_id"]]
    candidates = ("uniform", "spheromak", "quadrupole")
    registry = {
        "schema_version": 1,
        "experiments": [
            {
                "id": "equal-budget-analytic-fields-20261219",
                "date_utc": comparison["date_utc"],
                "simulator_version": "unversioned historical snapshot",
                "validation_status": "preliminary; superseded integrator; optimizer family score biased",
                "parameters": comparison["protocol"],
                "configurations": list(candidates),
                "results": comparison["summary"],
                "validation": comparison["field_equation_checks"],
                "known_limitations": [
                    "Historical first-order field sampling; preserve as historical evidence only.",
                    "Only three paired seeds and test particles; no collective plasma.",
                    "Equal RMS is not equal external coil engineering cost.",
                ],
                "artifacts": {
                    "comparison": artifacts["equal_budget_comparison.json"],
                    "optimizer": artifacts["optimization.json"],
                },
            },
            {
                "id": "external-filament-evolution-20261220",
                "date_utc": coil["run_utc"],
                "simulator_version": coil.get("simulator_version", __version__),
                "validation_status": "preliminary; internal numerical checks; SIMSOPT not run",
                "parameters": coil["protocol"],
                "configurations": [
                    {"kind": "three external planar circular filaments", "best_id": coil["best_id"]},
                    "uniform reference",
                    "force-free spherical reference",
                ],
                "results": {
                    "evaluated_designs": len(coil["evaluations"]),
                    "generations_including_initial": len(coil["history"]),
                    "best_design_id": best["id"],
                    "training_retained": best["retained"],
                    "training_particles": best["metrics"]["particle_count"],
                    "independent_validation_rows": len(coil["validation"]),
                },
                "validation": coil["checks"],
                "known_limitations": [
                    "Three planar loops only; no free-space coil routes or coil engineering constraints.",
                    "RMS normalization applies only inside the unit sphere; field energy outside is not modeled.",
                    "The score does not optimize coil size, total wire length, or engineering cost.",
                    "Validation seeds were used in earlier project studies and are not fully blind.",
                    "Test-particle retention is not collective-plasma energy confinement.",
                    "SIMSOPT is not installed in the execution environment.",
                ],
                "artifacts": {"search": artifacts["coil_search.json"]},
            },
        ],
    }
    serialized = json.dumps(registry, indent=2, ensure_ascii=False)
    (destination / "experiments.json").write_text(serialized + "\n", encoding="utf-8")
    archive = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Historial de investigación</title><style>*{box-sizing:border-box}body{font:16px system-ui;max-width:950px;margin:auto;padding:20px;background:#0b1728;color:#edf5ff}a{color:#74d8ef}article{padding:16px;margin:12px 0;background:#15263a;border-radius:8px}table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border-bottom:1px solid #526b86;padding:8px;text-align:left;overflow-wrap:anywhere;word-break:break-word}.notice{border-left:4px solid #ffbd69;padding:12px;background:#15263a}</style><main><p><a href=\"index.html\">Volver a Investigación evolutiva</a></p><h1>Historial de investigaciones</h1><p class=\"notice\">El historial conserva métodos y datos, incluso cuando un ensayo posterior descubre limitaciones en los anteriores. Los resultados históricos no se reescriben como si se hubieran calculado con versiones nuevas.</p><div id=\"records\"></div><p><a href=\"experiments.json\">Descargar manifiesto completo</a></p></main><script>const R=__REGISTRY__;for(const e of R.experiments){let a=document.createElement('article'),h=document.createElement('h2'),p=document.createElement('p'),table=document.createElement('table');h.textContent=e.id;p.textContent=`${e.date_utc} · simulador ${e.simulator_version} · ${e.validation_status}`;a.append(h,p);let rows=[['Parámetros',JSON.stringify(e.parameters)],['Configuraciones',JSON.stringify(e.configurations)],['Resultados',JSON.stringify(e.results)],['Validación',JSON.stringify(e.validation)],['Limitaciones',e.known_limitations.join('; ')]];for(const [k,v]of rows){let tr=document.createElement('tr'),th=document.createElement('th'),td=document.createElement('td');th.textContent=k;td.textContent=v;tr.append(th,td);table.append(tr)}a.append(table);for(const file of Object.values(e.artifacts)){let link=document.createElement('a');link.href=file.url;link.textContent='Descargar datos ('+file.sha256.slice(0,12)+'…)';link.style.marginRight='12px';a.append(link)}document.getElementById('records').append(a)}</script></html>"""
    (destination / "archive.html").write_text(
        archive.replace("__REGISTRY__", json.dumps(registry, separators=(",", ":"), ensure_ascii=False)),
        encoding="utf-8",
    )
    print(f"Archived {len(registry['experiments'])} experiments in docs/research")


if __name__ == "__main__":
    main()
