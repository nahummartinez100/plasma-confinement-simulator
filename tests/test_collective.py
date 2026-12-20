import json
import math
import shutil
import subprocess
import unittest
from pathlib import Path

from magconfine import HarrisSheet
from magconfine.collective import benchmark_data, central_difference

ROOT = Path(__file__).resolve().parents[1]


class HarrisSheetTests(unittest.TestCase):
    def setUp(self):
        self.model = HarrisSheet(half_width=0.8, field_scale=1.7)

    def test_total_pressure_is_constant_and_force_balance_is_exact(self):
        expected = self.model.field_scale**2 / (2.0 * self.model.mu0)
        for i in range(-80, 81):
            x = i * self.model.half_width / 10.0
            self.assertAlmostEqual(self.model.total_pressure(x), expected, places=14)
            self.assertAlmostEqual(self.model.force_balance_residual_x(x), 0.0, places=14)

    def test_ampere_law_and_pressure_force_converge_second_order(self):
        x = 0.37 * self.model.half_width
        h = 0.02 * self.model.half_width
        ampere_error = lambda step: abs(
            central_difference(lambda q: self.model.field(q)[1], x, step)
            - self.model.mu0 * self.model.current(x)[2]
        )
        force_error = lambda step: abs(
            central_difference(self.model.pressure, x, step)
            - (-self.model.current(x)[2] * self.model.field(x)[1])
        )
        self.assertAlmostEqual(ampere_error(h) / ampere_error(h / 2.0), 4.0, delta=0.02)
        self.assertAlmostEqual(force_error(h) / force_error(h / 2.0), 4.0, delta=0.02)

    def test_isothermal_closure_and_symmetry(self):
        for x in (-2.0, -0.5, 0.0, 0.5, 2.0):
            bx, by, bz = self.model.field(x)
            self.assertEqual((bx, bz), (0.0, 0.0))
            self.assertAlmostEqual(self.model.field(-x)[1], -by)
            self.assertGreaterEqual(self.model.pressure(x), 0.0)
            self.assertAlmostEqual(
                self.model.pressure(x),
                self.model.density(x) * self.model.thermal_energy,
            )
        self.assertAlmostEqual(self.model.field(0.0)[1], 0.0)
        self.assertAlmostEqual(
            self.model.pressure(0.0),
            self.model.field_scale**2 / (2.0 * self.model.mu0),
        )

    def test_benchmark_reports_finite_difference_convergence_and_data(self):
        data = benchmark_data(self.model, samples=81)
        validation = data["validation"]
        self.assertEqual(len(data["profile"]), 81)
        self.assertLess(validation["max_analytic_force_balance_residual"], 1.0e-14)
        self.assertLess(validation["max_total_pressure_deviation"], 1.0e-14)
        force_ratio = (
            validation["finite_difference_force_residual_h"]
            / validation["finite_difference_force_residual_h_over_2"]
        )
        ampere_ratio = (
            validation["finite_difference_ampere_residual_h"]
            / validation["finite_difference_ampere_residual_h_over_2"]
        )
        self.assertAlmostEqual(force_ratio, 4.0, delta=0.03)
        self.assertAlmostEqual(ampere_ratio, 4.0, delta=0.03)
        json.dumps(data, allow_nan=False)

    def test_nonfinite_inputs_and_invalid_model_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            HarrisSheet(half_width=0.0)
        with self.assertRaises(ValueError):
            HarrisSheet(field_scale=math.inf)
        with self.assertRaises(ValueError):
            self.model.field(math.nan)
        with self.assertRaises(ValueError):
            self.model.current(math.inf)
        with self.assertRaises(ValueError):
            central_difference(lambda x: x, 0.0, 0.0)
        with self.assertRaises(ValueError):
            benchmark_data(samples=2)

    def test_published_viewer_is_a_static_calculation_not_animation(self):
        page = ROOT / "docs" / "collective" / "index.html"
        data_file = ROOT / "docs" / "collective" / "data" / "collective_harris_sheet.json"
        report_file = ROOT / "docs" / "collective" / "report.md"
        if not page.exists() or not data_file.exists() or not report_file.exists():
            self.skipTest("Run the collective benchmark and viewer scripts first")
        html = page.read_text(encoding="utf-8")
        data = json.loads(data_file.read_text(encoding="utf-8"))
        self.assertIn("equilibrio estático MHD 1D", html)
        self.assertIn("No se muestran bobinas", html)
        self.assertIn("Mostrar densidad", html)
        self.assertIn("No es una simulación dinámica", html)
        self.assertIn('id="temperature"', html)
        self.assertIn('id="pressurePeak"', html)
        self.assertIn('id="densityPeak"', html)
        self.assertIn('href="report.md"', html)
        self.assertIn("DESC: capacidades", report_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data["profile"]), 161)
        if shutil.which("node"):
            script = html.split("<script>", 1)[1].split("</script>", 1)[0]
            subprocess.run(
                ["node", "--check"],
                input=script,
                text=True,
                capture_output=True,
                check=True,
            )


if __name__ == "__main__":
    unittest.main()
