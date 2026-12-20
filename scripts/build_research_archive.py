"""Build an append-only experiment registry and downloadable snapshots."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

UNKNOWN_VERSION = "desconocida (no registrada en los datos de la ejecución)"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot(root: Path, experiment_id: str, source: Path) -> dict[str, str]:
    relative = Path("data") / experiment_id / source.name
    target = root / "docs" / "research" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if digest(target) != digest(source):
            raise FileExistsError(f"Refusing to overwrite archived artifact: {target}")
    else:
        shutil.copyfile(source, target)
    return {"url": relative.as_posix(), "sha256": digest(target)}


def _run_id(prefix: str, run_utc: str, sources: dict[str, Path]) -> str:
    try:
        stamp = datetime.fromisoformat(run_utc.replace("Z", "+00:00")).strftime(
            "%Y%m%dT%H%M%SZ"
        )
    except ValueError:
        stamp = "unknown-date"
    fingerprint = hashlib.sha256(
        "".join(f"{name}:{digest(path)};" for name, path in sorted(sources.items())).encode()
    ).hexdigest()[:10]
    return f"{prefix}-{stamp}-{fingerprint}"


def _already_archived(
    experiments: list[dict], prefix: str, run_utc: str, sources: dict[str, Path]
) -> bool:
    return any(
        entry.get("id", "").startswith(prefix)
        and entry.get("date_utc") == run_utc
        and all(
            entry.get("artifacts", {}).get(name, {}).get("sha256") == digest(path)
            for name, path in sources.items()
        )
        for entry in experiments
    )


def _coil_record(root: Path, data: dict, source: Path, prefix: str) -> dict:
    run_utc = data.get("run_utc") or "fecha no registrada"
    experiment_id = _run_id(prefix, run_utc, {"search": source})
    best = data["evaluations"][data["best_id"]]
    generations = max(
        (row.get("generation", -1) for row in data["history"]),
        default=-1,
    ) + 1
    return {
        "id": experiment_id,
        "date_utc": run_utc,
        "simulator_version": data.get("simulator_version") or UNKNOWN_VERSION,
        "validation_status": (
            "piloto preliminar; población y muestra pequeñas; no valida "
            "generalización"
            if prefix.endswith("pilot")
            else "preliminar; comprobaciones numéricas internas; SIMSOPT no ejecutado"
        ),
        "parameters": data["protocol"],
        "configurations": [
            {"kind": "three external planar circular filaments", "best_id": best["id"]}
        ],
        "results": {
            "evaluated_designs": len(data["evaluations"]),
            "generations_including_initial": generations,
            "best_design_id": best["id"],
            "training_retained": best["retained"],
            "training_particles": best["metrics"]["particle_count"],
            "validation_rows": len(data.get("validation", [])),
        },
        "validation": data.get("checks", {}),
        "known_limitations": [
            "The pilot uses a small population and only eight training particles."
            if prefix.endswith("pilot")
            else "Three planar loops only; no free-space coil routes or coil engineering constraints.",
            "RMS normalization applies only inside the unit sphere; field energy outside is not modeled.",
            "The score does not optimize coil size, total wire length, or engineering cost.",
            "Test-particle retention is not collective-plasma energy confinement.",
            "SIMSOPT is not installed in the execution environment.",
        ],
        "artifacts": {"search": _snapshot(root, experiment_id, source)},
    }


def _comparison_record(
    root: Path,
    comparison: dict,
    comparison_source: Path,
    optimization_source: Path,
) -> dict:
    sources = {
        "comparison": comparison_source,
        "optimizer": optimization_source,
    }
    run_utc = comparison.get("date_utc") or "fecha no registrada"
    experiment_id = _run_id("equal-budget-analytic-fields", run_utc, sources)
    return {
        "id": experiment_id,
        "date_utc": run_utc,
        "simulator_version": UNKNOWN_VERSION,
        "validation_status": "preliminar; historial de comparación de campos analíticos",
        "parameters": comparison["protocol"],
        "configurations": ["uniform", "spheromak", "quadrupole"],
        "results": comparison["summary"],
        "validation": comparison["field_equation_checks"],
        "known_limitations": [
            "Historical first-order field sampling; preserve as historical evidence only.",
            "Only three paired seeds and test particles; no collective plasma.",
            "Equal RMS is not equal external coil engineering cost.",
        ],
        "artifacts": {
            name: _snapshot(root, experiment_id, source)
            for name, source in sources.items()
        },
    }


def _collective_record(root: Path, data: dict, source: Path) -> dict:
    run_utc = data.get("run_utc") or "fecha no registrada"
    experiment_id = _run_id("collective-harris-sheet", run_utc, {"result": source})
    return {
        "id": experiment_id,
        "date_utc": run_utc,
        "simulator_version": "desconocida (no se registra revisión del código)",
        "validation_status": "benchmark analítico MHD estático validado matemáticamente; no es simulación dinámica",
        "parameters": data["parameters"],
        "configurations": ["planar Harris current sheet; 1D static isothermal equilibrium"],
        "results": {
            "samples": len(data["profile"]),
            "max_analytic_force_balance_residual": data["validation"][
                "max_analytic_force_balance_residual"
            ],
            "max_total_pressure_deviation": data["validation"][
                "max_total_pressure_deviation"
            ],
            "finite_difference_force_residual_h": data["validation"][
                "finite_difference_force_residual_h"
            ],
            "finite_difference_force_residual_h_over_2": data["validation"][
                "finite_difference_force_residual_h_over_2"
            ],
        },
        "validation": data["validation"],
        "known_limitations": [
            "One-dimensional planar equilibrium with translational symmetry; no closed 3D flux surfaces.",
            "Static single-fluid MHD closure only; no dynamics, stability, transport, or fusion heating.",
            "Analytical benchmark does not derive its field from external coils.",
            "Normalized units are not a physical reactor or device operating point.",
        ],
        "artifacts": {"result": _snapshot(root, experiment_id, source)},
    }


def _repair_unrecorded_versions(root: Path, experiments: list[dict]) -> None:
    for experiment in experiments:
        if experiment.get("id", "").startswith("equal-budget-analytic-fields-"):
            experiment["simulator_version"] = UNKNOWN_VERSION
        for artifact in experiment.get("artifacts", {}).values():
            path = root / "docs" / "research" / artifact.get("url", "")
            if path.is_file() and path.suffix == ".json":
                try:
                    saved_result = json.loads(path.read_text(encoding="utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if "evaluations" in saved_result and not saved_result.get(
                    "simulator_version"
                ):
                    experiment["simulator_version"] = UNKNOWN_VERSION
                    break


def build(root: Path = ROOT) -> dict:
    destination = root / "docs" / "research"
    destination.mkdir(parents=True, exist_ok=True)
    sources = {
        "coil": root / "results" / "coil_search.json",
        "pilot": root / "results" / "coil_search_pilot.json",
        "comparison": root / "results" / "equal_budget_comparison.json",
        "optimization": root / "results" / "optimization.json",
        "collective": root / "results" / "collective_harris_sheet.json",
    }
    data = {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in sources.items()
    }

    manifest_path = destination / "experiments.json"
    if manifest_path.exists():
        registry = json.loads(manifest_path.read_text(encoding="utf-8"))
        experiments = registry.setdefault("experiments", [])
    else:
        experiments = []
        registry = {"schema_version": 1, "experiments": experiments}

    comparison_run_utc = data["comparison"].get("date_utc") or "fecha no registrada"
    comparison_sources = {
        "comparison": sources["comparison"],
        "optimizer": sources["optimization"],
    }
    if not _already_archived(
        experiments,
        "equal-budget-analytic-fields-",
        comparison_run_utc,
        comparison_sources,
    ):
        experiments.append(
            _comparison_record(
                root,
                data["comparison"],
                sources["comparison"],
                sources["optimization"],
            )
        )

    for key, prefix in (
        ("coil", "external-filament-evolution"),
        ("pilot", "external-filament-pilot"),
    ):
        run_utc = data[key].get("run_utc") or "fecha no registrada"
        if not _already_archived(
            experiments, prefix, run_utc, {"search": sources[key]}
        ):
            experiments.append(_coil_record(root, data[key], sources[key], prefix))

    collective_run_utc = data["collective"].get("run_utc") or "fecha no registrada"
    if not _already_archived(
        experiments,
        "collective-harris-sheet-",
        collective_run_utc,
        {"result": sources["collective"]},
    ):
        experiments.append(
            _collective_record(root, data["collective"], sources["collective"])
        )

    _repair_unrecorded_versions(root, experiments)
    experiments.sort(key=lambda entry: (entry.get("date_utc", ""), entry.get("id", "")))
    serialized = json.dumps(registry, indent=2, ensure_ascii=False)
    manifest_path.write_text(serialized + "\n", encoding="utf-8")
    archive = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Historial de investigación</title><style>*{box-sizing:border-box}body{font:16px system-ui;max-width:950px;margin:auto;padding:20px;background:#0b1728;color:#edf5ff}a{color:#74d8ef}article{padding:16px;margin:12px 0;background:#15263a;border-radius:8px}table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border-bottom:1px solid #526b86;padding:8px;text-align:left;overflow-wrap:anywhere;word-break:break-word}.notice{border-left:4px solid #ffbd69;padding:12px;background:#15263a}</style><main><p><a href="index.html">Volver a Investigación evolutiva</a></p><h1>Historial de investigaciones</h1><p class="notice">El historial conserva métodos y datos, incluso cuando un ensayo posterior descubre limitaciones en los anteriores. Los resultados históricos no se reescriben como si se hubieran calculado con versiones nuevas.</p><div id="records"></div><p><a href="experiments.json">Descargar manifiesto completo</a></p></main><script>const R=__REGISTRY__;for(const e of R.experiments){let a=document.createElement('article'),h=document.createElement('h2'),p=document.createElement('p'),table=document.createElement('table');h.textContent=e.id;p.textContent=`${e.date_utc} · simulador ${e.simulator_version} · ${e.validation_status}`;a.append(h,p);let rows=[['Parámetros',JSON.stringify(e.parameters)],['Configuraciones',JSON.stringify(e.configurations)],['Resultados',JSON.stringify(e.results)],['Validación',JSON.stringify(e.validation)],['Limitaciones',e.known_limitations.join('; ')]];for(const [k,v]of rows){let tr=document.createElement('tr'),th=document.createElement('th'),td=document.createElement('td');th.textContent=k;td.textContent=v;tr.append(th,td);table.append(tr)}a.append(table);for(const file of Object.values(e.artifacts)){let link=document.createElement('a');link.href=file.url;link.textContent='Descargar datos ('+file.sha256.slice(0,12)+'…)';link.style.marginRight='12px';a.append(link)}document.getElementById('records').append(a)}</script></html>"""
    (destination / "archive.html").write_text(
        archive.replace(
            "__REGISTRY__",
            json.dumps(registry, separators=(",", ":"), ensure_ascii=False),
        ),
        encoding="utf-8",
    )
    return registry


def main() -> None:
    registry = build()
    print(f"Archived {len(registry['experiments'])} experiments in docs/research")


if __name__ == "__main__":
    main()
