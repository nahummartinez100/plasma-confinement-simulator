import importlib.util
import unittest

from magconfine.coils import Coil
from magconfine.simsopt_bridge import build_simsopt_field, compare_coil_fields


class SimsoptBridgeTests(unittest.TestCase):
    def test_missing_optional_dependency_is_reported_without_fallback(self):
        if importlib.util.find_spec("simsopt") is not None:
            self.skipTest("SIMSOPT is installed; exercise the real comparison instead")
        with self.assertRaisesRegex(RuntimeError, "SIMSOPT integration requires"):
            build_simsopt_field((Coil(0.7, 0.3, 1.2, 0.9, 0.8),))

    @unittest.skipUnless(importlib.util.find_spec("simsopt"), "SIMSOPT is not installed")
    def test_real_simsopt_comparison_uses_normalized_same_points(self):
        coils = (Coil(0.7, 0.3, 1.2, 0.9, 0.8), Coil(2.0, 2.4, 1.5, 1.4, -0.5))
        points = ((0.0, 0.0, 0.0), (0.2, 0.1, 0.1), (-0.3, 0.1, 0.2), (0.1, -0.4, 0.2))
        result = compare_coil_fields(coils, points, segments=64, quadrature_points=512)
        self.assertEqual(result["points"], len(points))
        self.assertLess(result["relative_rms_vector_error"], 0.01)


if __name__ == "__main__":
    unittest.main()
