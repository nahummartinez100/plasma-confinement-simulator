import math
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from magconfine.field import SpheromakField, UniformField, QuadrupoleField
from magconfine.visualization import (
    build_visualization_data,
    trace_field_line,
    write_visualization,
)
from magconfine.particles import Particle, boris_step, simulate_particle, speed
from magconfine.experiment import (
    ExperimentMetrics,
    FieldConfiguration,
    ParticleConfiguration,
    summarize_experiment,
)
from magconfine.optimizer import (
    Candidate,
    candidate_score,
    differential_evolution,
    evaluate_candidate,
    independent_validation,
)
from magconfine.particles import ParticleResult
from magconfine.comparison import (
    comparison_particles,
    field_equation_checks,
    field_rms,
    normalized_field,
)


def divergence(field, point, h):
    x, y, z = point
    derivatives = []
    for axis in range(3):
        plus = [x, y, z]
        minus = [x, y, z]
        plus[axis] += h
        minus[axis] -= h
        bplus = field.cartesian(*plus)
        bminus = field.cartesian(*minus)
        derivatives.append((bplus[axis] - bminus[axis]) / (2.0 * h))
    return sum(derivatives)


def curl(field, point, h):
    x, y, z = point

    def derivative(component, axis):
        plus = [x, y, z]
        minus = [x, y, z]
        plus[axis] += h
        minus[axis] -= h
        return (
            field.cartesian(*plus)[component]
            - field.cartesian(*minus)[component]
        ) / (2.0 * h)

    return (
        derivative(2, 1) - derivative(1, 2),
        derivative(0, 2) - derivative(2, 0),
        derivative(1, 0) - derivative(0, 1),
    )


class SpheromakFieldTests(unittest.TestCase):
    def setUp(self):
        self.field = SpheromakField(radius=1.0, central_field=1.0)

    def test_center_is_normalized_and_regular_on_axis(self):
        self.assertEqual(self.field.cartesian(0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        bx, by, bz = self.field.cartesian(0.0, 0.0, 0.3)
        self.assertEqual((bx, by), (0.0, 0.0))
        self.assertTrue(math.isfinite(bz))
        self.assertAlmostEqual(self.field.cartesian(0.0, 0.0, -0.3)[2], bz)

    def test_boundary_is_a_magnetic_flux_surface(self):
        for theta in (0.2, 0.7, 1.1, 1.8, 2.7):
            br, _, _ = self.field.spherical(1.0, theta)
            self.assertAlmostEqual(br, 0.0, delta=2.0e-14)

    def test_divergence_is_numerically_zero(self):
        points = ((0.21, 0.16, 0.18), (-0.22, 0.13, 0.31), (0.31, -0.19, -0.2))
        for point in points:
            residual = divergence(self.field, point, 1.0e-4)
            self.assertLess(abs(residual), 2.0e-7, (point, residual))

    def test_curl_is_lambda_times_field(self):
        points = ((0.21, 0.16, 0.18), (-0.22, 0.13, 0.31), (0.31, -0.19, -0.2))
        for point in points:
            numerical_curl = curl(self.field, point, 1.0e-4)
            magnetic_field = self.field.cartesian(*point)
            residual = math.sqrt(
                sum(
                    (actual - self.field.lam * expected) ** 2
                    for actual, expected in zip(numerical_curl, magnetic_field)
                )
            )
            self.assertLess(residual, 3.0e-7, (point, residual))

    def test_invalid_parameters_and_points_are_rejected(self):
        for kwargs in (
            {"radius": 0.0},
            {"central_field": -1.0},
            {"radius": math.inf},
            {"central_field": math.nan},
        ):
            with self.assertRaises(ValueError):
                SpheromakField(**kwargs)
        with self.assertRaises(ValueError):
            self.field.cartesian(1.1, 0.0, 0.0)
        with self.assertRaises(ValueError):
            self.field.spherical(-0.1, 0.0)
        with self.assertRaises(ValueError):
            self.field.cartesian(math.nan, 0.0, 0.0)
        with self.assertRaises(ValueError):
            self.field.spherical(0.1, math.inf)

    def test_field_line_trace_stays_inside_and_starts_at_seed(self):
        seed = (0.25, 0.1, 0.2)
        line = trace_field_line(self.field, seed, max_steps=120)
        self.assertGreater(len(line), 2)
        midpoint = len(line) // 2
        self.assertAlmostEqual(line[midpoint][0], seed[0], delta=0.03)
        tangent = tuple(line[midpoint + 1][i] - line[midpoint][i] for i in range(3))
        magnetic_field = self.field.cartesian(*seed)
        magnitude = math.sqrt(sum(value * value for value in magnetic_field))
        alignment = sum(
            tangent[i] * magnetic_field[i] / magnitude for i in range(3)
        ) / math.sqrt(sum(value * value for value in tangent))
        self.assertGreater(alignment, 0.99)
        for point in line:
            self.assertLessEqual(math.sqrt(sum(value * value for value in point)), 1.000001)

    def test_field_line_on_boundary_is_integrated_without_leaving_domain(self):
        line = trace_field_line(self.field, (1.0, 0.0, 0.0), max_steps=40)
        self.assertGreater(len(line), 2)
        for point in line:
            self.assertLessEqual(math.sqrt(sum(value * value for value in point)), 1.000001)

    def test_visualization_vectors_are_calculated_from_model(self):
        data = build_visualization_data(self.field)
        self.assertEqual(len(data["lines"]), 24)
        self.assertEqual(len(data["vectors"]), 80)
        for sample in data["vectors"]:
            point = tuple(value * self.field.radius for value in sample["position"])
            actual = self.field.cartesian(*point)
            magnitude = math.sqrt(sum(value * value for value in actual))
            direction = tuple(value / magnitude for value in actual)
            for expected, calculated in zip(sample["direction"], direction):
                self.assertAlmostEqual(expected, calculated, places=12)

    def test_generated_viewer_is_self_contained_and_has_interaction_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "index.html"
            write_visualization(output, self.field)
            html = output.read_text(encoding="utf-8")
        self.assertIn("const DATA={", html)
        self.assertNotIn("__FIELD_DATA__", html)
        self.assertNotIn("https://", html)
        self.assertIn('id="showLines"', html)
        self.assertIn('id="saveImage"', html)
        self.assertIn("not particle or plasma trajectories", html)

    def test_particle_viewer_template_is_complete_and_self_contained(self):
        from magconfine.particle_viewer_template import HTML_TEMPLATE

        html = HTML_TEMPLATE.replace("__FIELD_DATA__", '{"lines":[],"vectors":[]}')
        for identifier in (
            "cameraMode",
            "particleStart",
            "particlePause",
            "particleReset",
            "particleSpeed",
            "chargeToMass",
            "particleDt",
            "particleSteps",
            "showParticles",
            "fieldConfig",
            "fieldStrength",
            "domainRadius",
            "loadBest",
            "exportOptimization",
            "optimizationFile",
        ):
            self.assertIn(f'id="{identifier}"', html)
        self.assertIn("Rotación orbital", html)
        self.assertIn("Rotación libre tipo trackball", html)
        self.assertIn("Rotación restringida a un eje", html)
        self.assertIn("function boris(", html)
        self.assertIn("No confundir:", html)


class ChargedParticleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is needed to execute browser JavaScript")
    def test_browser_boris_matches_python_in_nonuniform_field(self):
        from magconfine.particle_viewer_template import HTML_TEMPLATE
        lines = HTML_TEMPLATE.splitlines()
        cross = next(line for line in lines if line.startswith("function cross("))
        boris = next(line for line in lines if line.startswith("function boris("))
        script = """
const document={getElementById:()=>({value:"1"})};
function fieldAt(x,y,z){return [x,y,-2*z]}
""" + cross + "\n" + boris + """
let p={pos:[0.2,0.1,-0.15],vel:[0.3,0.2,0.1],qom:1};
for(let i=0;i<100;i++)boris(p,0.005);
console.log(JSON.stringify(p));
"""
        output = subprocess.run(
            ["node", "-"], input=script, text=True, capture_output=True, check=True
        )
        result = json.loads(output.stdout)
        position, velocity = (0.2, 0.1, -0.15), (0.3, 0.2, 0.1)
        for _ in range(100):
            position, velocity = boris_step(
                position, velocity, 1, 0.005,
                lambda x, y, z: (x, y, -2*z), field_domain_radius=1,
            )
        for actual, expected in zip(result["pos"] + result["vel"], position + velocity):
            self.assertAlmostEqual(actual, expected, places=12)
        self.assertAlmostEqual(speed(tuple(result["vel"])), speed((0.3, 0.2, 0.1)), places=12)

    def test_uniform_field_is_defined_and_divergence_free(self):
        field = UniformField(radius=1.0, central_field=2.0)
        self.assertEqual(field.cartesian(0.2, -0.3, 0.4), (0.0, 0.0, 2.0))
        self.assertEqual(divergence(field, (0.2, -0.3, 0.4), 1.0e-4), 0.0)

    def test_quadrupole_is_divergence_free_and_curl_free(self):
        field = QuadrupoleField(radius=1.0, gradient=1.2)
        point = (0.2, -0.3, 0.4)
        self.assertLess(abs(divergence(field, point, 1.0e-4)), 2.0e-7)
        numerical_curl = curl(field, point, 1.0e-4)
        self.assertLess(math.sqrt(sum(v * v for v in numerical_curl)), 2.0e-7)

    def test_equal_budget_field_families_and_shared_particle_protocol(self):
        rms = [
            field_rms(normalized_field(kind), resolution=20)
            for kind in ("uniform", "spheromak", "quadrupole")
        ]
        for value in rms:
            self.assertAlmostEqual(value, 1.0, delta=0.015)
        starts = comparison_particles(11)
        self.assertEqual(len(starts), 24)
        self.assertEqual({round(speed(item.velocity), 12) for item in starts}, {0.35})
        self.assertEqual(
            [item.position for item in starts],
            [item.position for item in comparison_particles(11)],
        )
        self.assertEqual(
            field_equation_checks("spheromak")["expected_curl_relation"],
            "curl(B)=lambda*B",
        )
        for kind in ("uniform", "spheromak", "quadrupole"):
            checks = field_equation_checks(kind)
            self.assertLess(checks["max_abs_divergence"], 2.0e-8)
            self.assertLess(checks["max_curl_relation_residual"], 2.0e-7)

    def test_uniform_b_boris_motion_is_circular_and_energy_is_conserved(self):
        uniform_b = lambda x, y, z: (0.0, 0.0, 1.0)
        initial = Particle(
            position=(0.2, 0.0, 0.0),
            velocity=(0.0, 0.2, 0.0),
            charge_to_mass=1.0,
            label="positive",
        )
        dt = 0.002
        result = simulate_particle(initial, uniform_b, dt, 3150, radius=1.0)
        final_position = result.trajectory[-1]
        final_speed = speed(result.particle.velocity)
        del final_speed

        radius = math.sqrt(final_position[0] ** 2 + final_position[1] ** 2)
        self.assertGreater(len(result.trajectory), 3000)
        self.assertAlmostEqual(radius, 0.2, delta=2.0e-3)
        self.assertLess(
            abs(result.kinetic_energy_final - result.kinetic_energy_initial),
            2.0e-10,
        )
        self.assertFalse(result.departed)

    def test_opposite_charge_has_opposite_initial_acceleration(self):
        uniform_b = lambda x, y, z: (0.0, 0.0, 1.0)
        position = (0.0, 0.0, 0.0)
        velocity = (1.0, 0.0, 0.0)

        positive_position, positive_velocity = boris_step(
            position, velocity, 1.0, 0.001, uniform_b
        )
        negative_position, negative_velocity = boris_step(
            position, velocity, -1.0, 0.001, uniform_b
        )
        self.assertLess(positive_velocity[1], 0.0)
        self.assertGreater(negative_velocity[1], 0.0)
        self.assertAlmostEqual(positive_position[0], negative_position[0])

    def test_particle_departure_is_detected_and_recorded(self):
        uniform_b = lambda x, y, z: (0.0, 0.0, 1.0)
        particle = Particle(
            position=(0.95, 0.0, 0.0),
            velocity=(1.0, 0.0, 0.0),
            charge_to_mass=0.0,
            label="test",
        )
        result = simulate_particle(particle, uniform_b, 0.01, 100, radius=1.0)
        self.assertTrue(result.departed)
        self.assertIsNotNone(result.departure_step)
        self.assertAlmostEqual(result.departure_time, 0.05, places=12)
        self.assertAlmostEqual(math.sqrt(sum(v * v for v in result.trajectory[-1])), 1.0)

    def test_particle_simulation_rejects_nonpositive_dt_and_boundary_seed(self):
        particle = Particle((0.2, 0.0, 0.0), (0.0, 0.1, 0.0), 1.0)
        uniform_b = lambda x, y, z: (0.0, 0.0, 1.0)
        with self.assertRaises(ValueError):
            simulate_particle(particle, uniform_b, 0.0, 10, radius=1.0)
        on_boundary = Particle((1.0, 0.0, 0.0), (0.0, 0.1, 0.0), 1.0)
        with self.assertRaises(ValueError):
            simulate_particle(on_boundary, uniform_b, 0.01, 10, radius=1.0)

    def test_boris_position_error_decreases_quadratically(self):
        uniform_b = lambda x, y, z: (0.0, 0.0, 1.0)
        particle = Particle(
            position=(0.0, 0.0, 0.0),
            velocity=(0.1, 0.0, 0.0),
            charge_to_mass=1.0,
            label="convergence",
        )
        final_time = 0.4
        exact = (0.1 * math.sin(final_time), 0.1 * (math.cos(final_time) - 1.0), 0.0)
        errors = []
        for dt in (0.02, 0.01):
            result = simulate_particle(
                particle,
                uniform_b,
                dt,
                round(final_time / dt),
                radius=1.0,
            )
            errors.append(math.dist(result.trajectory[-1], exact))
        self.assertGreater(errors[0] / errors[1], 3.5)

    def test_nonuniform_field_converges_to_independent_rk4(self):
        def field(x, y, z):
            return (x, y, -2 * z)

        def derivative(state):
            x, y, z, vx, vy, vz = state
            bx, by, bz = field(x, y, z)
            return (vx, vy, vz, vy * bz - vz * by, vz * bx - vx * bz, vx * by - vy * bx)

        def rk4(state, dt):
            a = derivative(state)
            b = derivative(tuple(v + dt * k / 2 for v, k in zip(state, a)))
            c = derivative(tuple(v + dt * k / 2 for v, k in zip(state, b)))
            d = derivative(tuple(v + dt * k for v, k in zip(state, c)))
            return tuple(v + dt * (k1 + 2*k2 + 2*k3 + k4) / 6 for v, k1, k2, k3, k4 in zip(state, a, b, c, d))

        initial = (0.2, 0.1, -0.15, 0.3, 0.2, 0.1)
        reference = initial
        for _ in range(2000):
            reference = rk4(reference, 0.0005)
        errors = []
        for steps in (10, 20, 40):
            position, velocity = initial[:3], initial[3:]
            for _ in range(steps):
                position, velocity = boris_step(position, velocity, 1.0, 1.0 / steps, field)
            errors.append(math.sqrt(sum((a-b)**2 for a, b in zip(position + velocity, reference))))
        self.assertGreater(errors[0] / errors[1], 3.5)
        self.assertGreater(errors[1] / errors[2], 3.5)

    def test_crossing_step_does_not_evaluate_field_outside_domain(self):
        field = UniformField(radius=1.0, central_field=1.0)
        particle = Particle((0.9999, 0.0, 0.0), (0.5, 0.0, 0.0), 1.0)
        result = simulate_particle(particle, field.cartesian, 0.01, 2, 1.0)
        self.assertTrue(result.departed)
        self.assertLess(result.departure_time, 0.01)


class ExperimentSchemaTests(unittest.TestCase):
    def test_full_retention_is_scored_as_full_censored_residence(self):
        particle = Particle((0.0, 0.0, 0.0), (0.0, 0.35, 0.0), 1.0)
        retained = ParticleResult(
            particle, ((0.0, 0.0, 0.0),), False, None, None, 0.06125, 0.06125
        )
        exited = ParticleResult(
            particle,
            ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
            True,
            1,
            0.004,
            0.06125,
            0.06125,
        )
        candidate = Candidate("uniform", 1.0, 1.0)
        retained_metrics = ExperimentMetrics(1, 1.0, 0.0, None, 0.0, 0.0, 0, 0.0)
        escaped_metrics = ExperimentMetrics(1, 0.0, 1.0, 0.004, 0.0, 0.0, 1, 0.004)
        retained_score = candidate_score(
            candidate, (retained,), retained_metrics, dt=0.004, max_steps=1
        )
        escaped_score = candidate_score(
            candidate, (exited,), escaped_metrics, dt=0.004, max_steps=1
        )
        self.assertAlmostEqual(retained_score, 0.9)
        self.assertGreater(retained_score, escaped_score)
        for kind, gradient in (("spheromak", 0.0), ("quadrupole", 1.0)):
            self.assertEqual(
                retained_score,
                candidate_score(Candidate(kind, 1.0, 1.0, gradient), (retained,), retained_metrics, 0.004, 1),
            )

    def test_experiment_metrics_are_normalized_and_reproducible(self):
        inside = Particle(
            position=(0.0, 0.0, 0.0),
            velocity=(0.0, 0.1, 0.0),
            charge_to_mass=1.0,
        )
        outside = Particle(
            position=(0.95, 0.0, 0.0),
            velocity=(1.0, 0.0, 0.0),
            charge_to_mass=0.0,
        )
        uniform = lambda x, y, z: (0.0, 0.0, 1.0)
        results = (
            simulate_particle(inside, uniform, 0.01, 100, radius=1.0),
            simulate_particle(outside, uniform, 0.01, 100, radius=1.0),
        )
        metrics = summarize_experiment(results, 0.01)
        self.assertEqual(metrics.particle_count, 2)
        self.assertEqual(metrics.retained_fraction, 0.5)
        self.assertEqual(metrics.escaped_fraction, 0.5)
        self.assertIsNotNone(metrics.mean_exit_time)
        self.assertGreaterEqual(metrics.maximum_relative_energy_drift, 0.0)

    def test_experiment_parameters_reject_invalid_values(self):
        with self.assertRaises(ValueError):
            FieldConfiguration("dipole", 1.0, 1.0)
        with self.assertRaises(ValueError):
            FieldConfiguration("spheromak", 0.0, 1.0)
        with self.assertRaises(ValueError):
            ParticleConfiguration(0.35, 2.0, 0.0, 100, 4)
        with self.assertRaises(ValueError):
            Candidate("uniform", 1.0, 2.0)

    def test_candidate_evaluation_and_optimizer_are_reproducible(self):
        candidate = Candidate("uniform", 1.0, 1.0)
        first = evaluate_candidate(candidate)
        second = evaluate_candidate(candidate)
        self.assertEqual(first.score, second.score)
        self.assertEqual(first.metrics.retained_fraction, second.metrics.retained_fraction)

        search_one = differential_evolution(
            seed=2026,
            population_size=4,
            generations=2,
        )
        search_two = differential_evolution(
            seed=2026,
            population_size=4,
            generations=2,
        )
        self.assertEqual(search_one["best"], search_two["best"])
        self.assertEqual(len(search_one["history"]), 2)
        self.assertGreater(len(search_one["best"]), 0)
        self.assertEqual(
            {item["candidate"]["field_strength"] for item in search_one["best"]},
            {1.0},
        )
        self.assertEqual({item["candidate"]["radius"] for item in search_one["best"]}, {1.0})

    def test_independent_validation_uses_finer_steps_and_new_seeds(self):
        validation = independent_validation(
            Candidate("uniform", 1.0, 1.0),
            dt_values=(0.002, 0.001),
        )
        self.assertTrue(validation["alternate_initial_conditions"])
        self.assertEqual(len(validation["runs"]), 2)
        self.assertEqual(validation["runs"][0]["metrics"]["particle_count"], 24)


if __name__ == "__main__":
    unittest.main()
