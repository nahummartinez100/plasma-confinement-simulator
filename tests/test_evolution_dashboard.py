import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from magconfine.evolution_viewer_template import EVOLUTION_VIEWER
from magconfine.coils import Coil, CoilField
from magconfine.particles import Particle, simulate_particle
from scripts.build_research_archive import build as build_research_archive

ROOT = Path(__file__).resolve().parents[1]


class EvolutionDashboardTests(unittest.TestCase):
    def test_template_supports_two_designs_fields_and_particle_orbits(self):
        for expected in (
            'id="generation"', 'id="design"', 'id="compare"',
            "function field(row,p)", "function orbit(row,start,velocity,qom)",
            "Biot–Savart", "Descargar registro completo",
        ):
            self.assertIn(expected, EVOLUTION_VIEWER)

    def test_saved_search_keeps_every_design_and_all_generations(self):
        data = json.loads((ROOT / "results" / "coil_search.json").read_text())
        self.assertEqual(len(data["evaluations"]), 100)
        self.assertEqual(len({json.dumps(x["coils"], sort_keys=True) for x in data["evaluations"]}), 100)
        self.assertEqual(len(data["history"]), 11)
        self.assertEqual(sum(row["status"] == "evaluated" for row in data["evaluations"]), 100)

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed to compare browser field calculations")
    def test_browser_biot_savart_and_orbits_match_python(self):
        data = json.loads((ROOT / "results" / "coil_search.json").read_text())
        row = data["evaluations"][data["best_id"]]
        functions = [
            line for line in EVOLUTION_VIEWER.splitlines()
            if line.startswith(("function vertices(", "function field(", "function orbit("))
        ]
        script = (
            f"const DATA={json.dumps({'protocol':data['protocol']})};"
            "const row=JSON.parse(process.env.ROW);"
            + "".join(functions)
            + "const p=[0.15,0.1,0.2];"
            + "const path=orbit(row,[0.1,0.1,0.1],[0.05,0.02,0.03],2);"
            + "console.log(JSON.stringify({b:field(row,p),path}));"
        )
        env = dict(os.environ, ROW=json.dumps(row))
        output = subprocess.run(
            ["node", "-e", script], env=env, text=True, capture_output=True, check=True
        )
        browser = json.loads(output.stdout)
        coils = tuple(Coil(**c) for c in row["coils"])
        field = CoilField(coils, data["protocol"]["segments_training"], row["current_scale"])
        expected_b = field.cartesian(0.15, 0.1, 0.2)
        for actual, expected in zip(browser["b"], expected_b):
            self.assertAlmostEqual(actual, expected, places=12)
        particle = Particle((0.1, 0.1, 0.1), (0.05, 0.02, 0.03), 2)
        expected_path = simulate_particle(
            particle, field.cartesian, 0.02, 200, radius=1.0
        ).trajectory
        self.assertEqual(len(browser["path"]), len(expected_path))
        for browser_point, python_point in zip(browser["path"], expected_path):
            for actual, expected in zip(browser_point, python_point):
                self.assertAlmostEqual(actual, expected, places=11)

    def test_archive_manifest_has_digests_and_validation_caveats(self):
        manifest_path = ROOT / "docs" / "research" / "experiments.json"
        if not manifest_path.exists():
            self.skipTest("Run scripts/build_research_archive.py first")
        manifest = json.loads(manifest_path.read_text())
        self.assertGreaterEqual(len(manifest["experiments"]), 4)
        pilot = next(
            experiment for experiment in manifest["experiments"]
            if experiment["id"].startswith("external-filament-pilot-")
        )
        unknown = "desconocida (no registrada en los datos de la ejecución)"
        self.assertEqual(pilot["simulator_version"], unknown)
        self.assertEqual(pilot["results"]["training_particles"], 8)
        search = next(
            experiment for experiment in manifest["experiments"]
            if experiment["id"].startswith("external-filament-evolution-")
        )
        self.assertEqual(search["simulator_version"], unknown)
        historical = next(
            experiment for experiment in manifest["experiments"]
            if experiment["id"] == "equal-budget-analytic-fields-20261219"
        )
        self.assertEqual(historical["simulator_version"], unknown)
        collective = next(
            experiment for experiment in manifest["experiments"]
            if experiment["id"].startswith("collective-harris-sheet-")
        )
        self.assertIn("estático", collective["validation_status"])
        self.assertEqual(collective["results"]["samples"], 161)
        for experiment in manifest["experiments"]:
            self.assertIn("validation_status", experiment)
            self.assertTrue(experiment["known_limitations"])
            for artifact in experiment["artifacts"].values():
                self.assertEqual(len(artifact["sha256"]), 64)
                artifact_path = ROOT / "docs" / "research" / artifact["url"]
                self.assertTrue(artifact_path.is_file())
                self.assertEqual(
                    hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                    artifact["sha256"],
                )
        self.assertIn(
            "versión no registrada",
            (ROOT / "docs" / "research" / "index.html").read_text(),
        )

    def test_archive_preserves_prior_runs_and_does_not_overwrite_snapshots(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            results = root / "results"
            research = root / "docs" / "research"
            old_artifact = research / "data" / "legacy" / "result.json"
            results.mkdir(parents=True)
            old_artifact.parent.mkdir(parents=True)
            for name in (
                "coil_search.json",
                "coil_search_pilot.json",
                "equal_budget_comparison.json",
                "optimization.json",
                "collective_harris_sheet.json",
            ):
                shutil.copyfile(ROOT / "results" / name, results / name)
            old_bytes = b'{"historical":true}\n'
            old_artifact.write_bytes(old_bytes)
            comparison_snapshot = research / "data" / "equal_budget_comparison.json"
            optimization_snapshot = research / "data" / "optimization.json"
            shutil.copyfile(results / "equal_budget_comparison.json", comparison_snapshot)
            shutil.copyfile(results / "optimization.json", optimization_snapshot)
            comparison_bytes = comparison_snapshot.read_bytes()
            optimization_bytes = optimization_snapshot.read_bytes()
            previous = {
                "id": "preserved-historical-run",
                "date_utc": "2020-01-01T00:00:00+00:00",
                "simulator_version": "unknown",
                "validation_status": "historical",
                "parameters": {},
                "configurations": [],
                "results": {},
                "validation": {},
                "known_limitations": ["preserve"],
                "artifacts": {
                    "data": {
                        "url": "data/legacy/result.json",
                        "sha256": hashlib.sha256(old_bytes).hexdigest(),
                    }
                },
            }
            comparison_result = json.loads(
                (results / "equal_budget_comparison.json").read_text()
            )
            previous_comparison = {
                "id": "equal-budget-analytic-fields-20261219",
                "date_utc": comparison_result["date_utc"],
                "simulator_version": "legacy",
                "validation_status": "historical",
                "parameters": comparison_result["protocol"],
                "configurations": [],
                "results": comparison_result["summary"],
                "validation": comparison_result["field_equation_checks"],
                "known_limitations": ["preserve"],
                "artifacts": {
                    "comparison": {
                        "url": "data/equal_budget_comparison.json",
                        "sha256": hashlib.sha256(comparison_snapshot.read_bytes()).hexdigest(),
                    },
                    "optimizer": {
                        "url": "data/optimization.json",
                        "sha256": hashlib.sha256(optimization_snapshot.read_bytes()).hexdigest(),
                    },
                },
            }
            research.mkdir(parents=True, exist_ok=True)
            (research / "experiments.json").write_text(json.dumps({
                "schema_version": 1,
                "experiments": [previous, previous_comparison],
            }))

            first = build_research_archive(root)
            self.assertIn(previous, first["experiments"])
            preserved_comparison = next(
                item for item in first["experiments"]
                if item["id"] == previous_comparison["id"]
            )
            self.assertEqual(preserved_comparison["simulator_version"], "desconocida (no registrada en los datos de la ejecución)")
            self.assertEqual(
                preserved_comparison["artifacts"]["comparison"]["url"],
                "data/equal_budget_comparison.json",
            )
            self.assertEqual(
                sum(item["id"].startswith("equal-budget-analytic-fields-")
                    for item in first["experiments"]),
                1,
            )
            coil_first = next(
                item for item in first["experiments"]
                if item["id"].startswith("external-filament-evolution-")
            )
            coil_snapshot = research / coil_first["artifacts"]["search"]["url"]
            snapshot_bytes = coil_snapshot.read_bytes()
            collective_first = next(
                item for item in first["experiments"]
                if item["id"].startswith("collective-harris-sheet-")
            )
            collective_snapshot = research / collective_first["artifacts"]["result"]["url"]
            collective_bytes = collective_snapshot.read_bytes()
            self.assertEqual(old_artifact.read_bytes(), old_bytes)
            repeated = build_research_archive(root)
            self.assertEqual(
                sum(item["id"].startswith("external-filament-pilot-")
                    for item in repeated["experiments"]),
                1,
            )
            self.assertEqual(
                sum(item["id"].startswith("external-filament-evolution-")
                    for item in repeated["experiments"]),
                1,
            )

            coil_result = json.loads((results / "coil_search.json").read_text())
            coil_result["run_utc"] = "2026-12-20T01:00:00+00:00"
            (results / "coil_search.json").write_text(json.dumps(coil_result))
            comparison_result["date_utc"] = "2026-12-20T01:01:00+00:00"
            (results / "equal_budget_comparison.json").write_text(
                json.dumps(comparison_result)
            )
            collective_result = json.loads(
                (results / "collective_harris_sheet.json").read_text()
            )
            collective_result["run_utc"] = "2026-12-20T01:02:00+00:00"
            (results / "collective_harris_sheet.json").write_text(
                json.dumps(collective_result)
            )
            second = build_research_archive(root)
            coil_runs = [
                item for item in second["experiments"]
                if item["id"].startswith("external-filament-evolution-")
            ]
            self.assertEqual(len(coil_runs), 2)
            comparison_runs = [
                item for item in second["experiments"]
                if item["id"].startswith("equal-budget-analytic-fields-")
            ]
            self.assertEqual(len(comparison_runs), 2)
            collective_runs = [
                item for item in second["experiments"]
                if item["id"].startswith("collective-harris-sheet-")
            ]
            self.assertEqual(len(collective_runs), 2)
            self.assertNotEqual(
                comparison_runs[0]["artifacts"]["comparison"]["url"],
                comparison_runs[1]["artifacts"]["comparison"]["url"],
            )
            self.assertIn(previous, second["experiments"])
            self.assertTrue(any(
                item["id"] == previous_comparison["id"]
                for item in second["experiments"]
            ))
            self.assertEqual(coil_snapshot.read_bytes(), snapshot_bytes)
            self.assertEqual(old_artifact.read_bytes(), old_bytes)
            self.assertEqual(comparison_snapshot.read_bytes(), comparison_bytes)
            self.assertEqual(optimization_snapshot.read_bytes(), optimization_bytes)
            added_comparison = next(
                item for item in comparison_runs
                if item["id"] != previous_comparison["id"]
            )
            added_artifact = research / added_comparison["artifacts"]["comparison"]["url"]
            self.assertTrue(added_artifact.is_file())
            self.assertEqual(collective_snapshot.read_bytes(), collective_bytes)
            added_collective = next(
                item for item in collective_runs
                if item["id"] != collective_first["id"]
            )
            self.assertTrue(
                (research / added_collective["artifacts"]["result"]["url"]).is_file()
            )
            third = build_research_archive(root)
            self.assertEqual(len(third["experiments"]), len(second["experiments"]))


if __name__ == "__main__":
    unittest.main()
