import math
import random
import unittest

from magconfine.coils import Coil, CoilField, normalized_coil_field, volume_rms
from magconfine.coil_search import mutate, random_coil, search
from magconfine.particles import boris_step


class CoilTests(unittest.TestCase):
    def test_closed_polygon_converges_to_analytic_circular_loop_axis(self):
        coil = Coil(0, 0, 1.2, 1.0, 1.0)
        expected = 2 * math.pi / (1 + 1.2**2)**1.5
        errors = []
        for n in (16, 32, 64):
            x, y, z = CoilField((coil,), n).cartesian(0, 0, 0)
            self.assertAlmostEqual(x, 0, places=12)
            self.assertAlmostEqual(y, 0, places=12)
            errors.append(abs(z - expected))
        self.assertGreater(errors[0] / errors[1], 3.8)
        self.assertGreater(errors[1] / errors[2], 3.8)

    def test_external_coils_are_divergence_and_curl_free_in_domain(self):
        coils = (Coil(0.7, 0.3, 1.2, 0.9, 0.8), Coil(2.0, 2.4, 1.5, 1.4, -0.5))
        field = normalized_coil_field(coils)
        for coil in coils:
            for point in coil.vertices(16):
                self.assertGreater(math.sqrt(sum(x*x for x in point)), 1.15)
        h = 1e-5
        p = (0.2, -0.1, 0.3)
        derivatives = []
        for axis in range(3):
            plus, minus = list(p), list(p)
            plus[axis] += h
            minus[axis] -= h
            bp, bm = field.cartesian(*plus), field.cartesian(*minus)
            derivatives.append(tuple((a-b)/(2*h) for a, b in zip(bp, bm)))
        div = sum(derivatives[i][i] for i in range(3))
        curl = (derivatives[1][2]-derivatives[2][1], derivatives[2][0]-derivatives[0][2], derivatives[0][1]-derivatives[1][0])
        self.assertLess(abs(div), 1e-8)
        self.assertLess(math.sqrt(sum(x*x for x in curl)), 1e-8)
        self.assertAlmostEqual(volume_rms(field, 8), 1.0, places=12)
        self.assertLess(abs(volume_rms(field, 12) - 1), 0.04)

    def test_mutation_is_bounded_and_reproducible(self):
        coils = tuple(random_coil(random.Random(i)) for i in range(3))
        self.assertEqual(mutate(coils, random.Random(123)), mutate(coils, random.Random(123)))
        for i in range(50):
            coils = mutate(coils, random.Random(i))
            self.assertTrue(all(c.distance >= 1.15 for c in coils))

    def test_rejects_near_zero_normalization_and_invalid_coils(self):
        with self.assertRaises(ValueError):
            normalized_coil_field((Coil(0, 0, 1.2, 1.0, 0.0),))
        with self.assertRaises(ValueError):
            Coil(0, 0, 1.0, 1.0, 1.0)

    def test_coil_particle_orbit_converges_to_independent_rk4(self):
        field = normalized_coil_field((Coil(0.7, 0.3, 1.2, 0.9, 0.8),))
        def rhs(state):
            x, y, z, vx, vy, vz = state
            bx, by, bz = field.cartesian(x, y, z)
            return (vx, vy, vz, vy*bz-vz*by, vz*bx-vx*bz, vx*by-vy*bx)

        def rk4(state, dt):
            a = rhs(state)
            b = rhs(tuple(x + dt*k/2 for x, k in zip(state, a)))
            c = rhs(tuple(x + dt*k/2 for x, k in zip(state, b)))
            d = rhs(tuple(x + dt*k for x, k in zip(state, c)))
            return tuple(x + dt*(k1+2*k2+2*k3+k4)/6 for x,k1,k2,k3,k4 in zip(state,a,b,c,d))

        initial = (0.1, 0.1, -0.1, 0.2, 0.1, 0.1)
        reference = initial
        for _ in range(500):
            reference = rk4(reference, 0.001)
        errors = []
        for steps in (10, 20, 40):
            position, velocity = initial[:3], initial[3:]
            for _ in range(steps):
                position, velocity = boris_step(position, velocity, 1, 0.5/steps, field.cartesian)
            errors.append(math.sqrt(sum((a-b)**2 for a,b in zip(position+velocity, reference))))
        self.assertGreater(errors[0] / errors[1], 3.5)
        self.assertGreater(errors[1] / errors[2], 3.5)

    def test_search_records_reproducible_designs_and_elitism(self):
        first = search(seed=17, population_size=2, generations=1)
        second = search(seed=17, population_size=2, generations=1)
        self.assertEqual(first["evaluations"], second["evaluations"])
        self.assertEqual(first["history"], second["history"])
        self.assertEqual(len(first["evaluations"]), 3)
        self.assertGreaterEqual(first["history"][1]["best_score"], first["history"][0]["best_score"])
        self.assertEqual(len(first["validation"]), 24)


if __name__ == "__main__":
    unittest.main()
