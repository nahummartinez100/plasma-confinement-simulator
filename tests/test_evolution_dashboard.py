import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

from magconfine.evolution_viewer_template import EVOLUTION_VIEWER
from magconfine.coils import Coil, CoilField
from magconfine.particles import Particle, simulate_particle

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
        self.assertEqual(len(manifest["experiments"]), 2)
        for experiment in manifest["experiments"]:
            self.assertIn("validation_status", experiment)
            self.assertTrue(experiment["known_limitations"])
            for artifact in experiment["artifacts"].values():
                self.assertEqual(len(artifact["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
