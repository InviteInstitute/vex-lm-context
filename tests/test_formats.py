"""Synthetic examples for Day 1 measurement semantics."""

import json
import unittest
from copy import deepcopy
from decimal import Decimal, localcontext

from vex_lm_context import parse_model, render
from vex_lm_context.examples import CASES, example
from vex_lm_context.schema import FEATURES, INDICATORS


def item(model, name):
    return next(g[name] for g in model["goal_indicators"].values() if name in g)


class FormatTests(unittest.TestCase):
    def test_all_cases_have_eight_indicators_and_six_levels(self):
        for case in CASES:
            with self.subTest(case=case):
                model = example(case)
                before = deepcopy(model)
                readable, evidence = render(model)
                self.assertEqual(before, model)
                self.assertEqual(
                    (readable, evidence), render(parse_model(json.dumps(model)))
                )
                for names in INDICATORS.values():
                    for name in names:
                        self.assertEqual(readable.count(f"  {name}:"), 1)
                for name in FEATURES:
                    self.assertIn(f"{name}=", readable)
                for key in ("run_id", "student", "session"):
                    self.assertNotIn(model["run"][key], readable + evidence)

    def test_fixed_order_and_unused_metadata(self):
        def reverse(d):
            if type(d) is not dict:
                return d
            return {k: reverse(v) for k, v in reversed(d.items())}

        m = example("tests")
        expected = render(m)
        m["run"].update(
            student="IGNORE", run_id="IGNORE", session="IGNORE", route="IGNORE"
        )
        m["question"] = "IGNORE"
        item(m, "weight_cleared")["rung_rule"] = "IGNORE"
        self.assertEqual(expected, render(reverse(m)))

    def test_decimal_context_cannot_change_the_views(self):
        expected = render(example())
        with localcontext() as ctx:
            ctx.prec = 2
            self.assertEqual(expected, render(example()))
        self.assertIn("13.85% path coverage", expected[0])
        self.assertIn("13.8%", expected[1])

    def test_exact_boundaries_and_adjacent_values(self):
        for kg, band, expected in [
            (0, "none", "2000 kg short"),
            (1, "initial_goal", "1999 kg short"),
            (1999, "initial_goal", "1 kg short"),
            (2000, "initial_goal", "goal exactly"),
            (2001, "secondary_goal", "met the 2,000 kg goal."),
            (2499, "secondary_goal", "met the 2,000 kg goal."),
            (2500, "secondary_goal", "met the 2,000 kg goal."),
            (2501, "high_goal", "met the 2,000 kg goal."),
            (3999, "high_goal", "met the 2,000 kg goal."),
            (4000, "advanced_goal", "met the 2,000 kg goal."),
        ]:
            with self.subTest(kg=kg):
                m = example()
                item(m, "weight_cleared").update(value=kg, rung=band)
                readable, evidence = render(m)
                self.assertIn(f"{kg} kg, rung={band}", readable)
                self.assertIn(expected, evidence)
                self.assertNotIn("2,500", evidence)
                self.assertNotIn("challenge", evidence)

    def test_missing_zero_and_incomplete_are_distinct(self):
        missing, unknown = render(example("missing"))
        self.assertIn("unknown (no_reading)", missing)
        self.assertIn("Do not assume zero", unknown)
        self.assertNotIn("kg short", unknown)
        self.assertIn("recorded 0 kg", render(example("zero"))[1])
        m = example("challenge")
        m["run"]["end_status"] = "no_end_recorded"
        evidence = render(m)[1]
        self.assertIn("Last recorded weight 2500 kg", evidence)
        self.assertIn("Final score unknown", evidence)
        self.assertIn("Last recorded position", evidence)
        self.assertNotIn("met the", evidence)

    def test_flagged_reading_and_missing_telemetry(self):
        for val in (False, "False", "false", "FALSE"):
            m = example()
            m["run"]["has_telemetry"] = val
            readable, evidence = render(m)
            self.assertEqual(readable.count("[unverified]"), 3)
            self.assertNotIn("1847", evidence)
            self.assertIn("Estimated endpoint", evidence)
        m = example()
        item(m, "weight_cleared")["flags"] = "uncertain_reading"
        readable, evidence = render(m)
        self.assertIn("[unverified]", readable)
        self.assertIn("Cleared weight unknown", evidence)
        self.assertIn("Recorded finish", evidence)

    def test_endpoint_disagreement_and_displacement_provenance(self):
        m = example("conflict")
        item(m, "robot_moved")["channel"] = "simulation"
        readable, evidence = render(m)
        self.assertIn("on_island_sim: off_island", readable)
        self.assertIn("Recorded finish: on the island", evidence)
        self.assertNotIn("off the island", evidence)
        self.assertIn("Actual displacement unknown", evidence)
        self.assertNotIn("386", evidence)
        item(m, "on_island_observed").update(
            abstain_reason="no_gps", value=None, rung=None
        )
        self.assertIn("Estimated endpoint off the island", render(m)[1])

    def test_near_contact_is_not_observed_pickup(self):
        for distance, rung, claim in [
            ("-0.00001", "attach_estimated", "contact possible"),
            (0, "attach_estimated", "contact possible"),
            ("0.00001", "armed_never_close", "by <0.1 mm"),
            (2.23, "armed_never_close", "by 2.2 mm"),
        ]:
            m = example()
            item(m, "plow_proximity_execution").update(value=distance, rung=rung)
            readable, evidence = render(m)
            self.assertIn("pickup unverified", evidence)
            self.assertIn(claim, evidence)
            if str(distance).startswith("-"):
                self.assertIn(">-0.001 mm", readable)
        m = example()
        item(m, "plow_proximity_execution").update(value=None, rung="not_armed")
        self.assertIn("never active during simulation", render(m)[1])
        item(m, "magnet_activation_intent").update(value=None, rung="absent")
        self.assertIn("with magnet off", render(m)[1])

    def test_simulation_only_withheld_for_dangerous_or_unknown_warnings(self):
        for flag in (
            "fabricated_motion",
            "nonfinite_numeric_clamped",
            "evidence_post_sim_exit",
            "new_warning",
        ):
            for source in ("fidelity", "on_island_sim"):
                with self.subTest(source=source, flag=flag):
                    m = example()
                    (m[source] if source == "fidelity" else item(m, source))[
                        "flags"
                    ] = flag
                    readable, evidence = render(m)
                    self.assertIn(flag, readable)
                    self.assertIn("withheld", evidence)
                    self.assertNotIn("Simulation only", evidence)
                    self.assertIn("1847", evidence)
                    self.assertIn("Code includes", evidence)
        for verdict in ("UNATTRIBUTED", "new_verdict"):
            m = example()
            m["fidelity"]["verdict"] = verdict
            self.assertIn("withheld", render(m)[1])

    def test_coverage_limits_and_shared_flags(self):
        m = example()
        for group in m["goal_indicators"].values():
            for entry in group.values():
                if entry["channel"] == "simulation":
                    entry["flags"] = "time_budget_exhausted;simulated_attainment"
        item(m, "debris_zone_coverage")["flags"] += ";debris_bracket_divergent"
        m["fidelity"]["verdict"] = "stopped"
        readable, evidence = render(m)
        self.assertEqual(readable.count("time_budget_exhausted"), 1)
        self.assertIn("shared flags=", readable)
        self.assertIn("time limit", evidence)
        self.assertIn("stopped early", evidence)
        self.assertIn("estimates diverged", evidence)
        self.assertNotIn("%", evidence)
        self.assertIn("contact possible", evidence)

    def test_technical_thresholds(self):
        for name, samples in {
            "debris_zone_coverage": [
                (0, "negligible"),
                (".05", "some"),
                (".1", "meaningful"),
                (".2", "systematic"),
                (1, "systematic"),
            ],
            "plow_approach_intent": [
                (190, "reached"),
                (380, "near"),
                (570, "approached"),
                (571, "never_close"),
            ],
            "robot_moved": [(99, "stationary"), (100, "moved")],
        }.items():
            for value, rung in samples:
                m = example()
                item(m, name).update(value=value, rung=rung)
                self.assertIn(name + ": " + rung, render(m)[0])
                item(m, name)["rung"] = "other"
                with self.assertRaises(ValueError):
                    render(m)

    def test_valid_tests_no_tests_and_reduced_certainty(self):
        m = example("tests")
        band = m["test_battery_bands"]["remain_on_island"]
        band.update(band_flags="band_model_disagreement", calibrated_probability="0.41")
        readable, evidence = render(m)
        self.assertIn("calibrated_probability=0.41", readable)
        self.assertIn("2 valid, 3 unscored", evidence)
        self.assertIn("reduced certainty from few trials", evidence)
        self.assertIn("band and model disagree", evidence)
        band.update(
            band="U/none_testable",
            score=None,
            valid_tests="0",
            calibrated_probability=None,
        )
        self.assertIn("boundary unassessed (0 valid tests)", render(m)[1])
        self.assertNotIn("Separate tests:", render(example())[1])

    def test_omit_unscored_program_features(self):
        m = example()
        levels = m["rubric_provisional"]["levels"]
        levels.update(control_structure="U/inconclusive")
        readable, evidence = render(m)
        self.assertIn("control_structure=U/inconclusive", readable)
        self.assertNotIn("Provisional program features", evidence)
        for k, values in FEATURES.items():
            levels[k] = len(values)
        for values in FEATURES.values():
            self.assertIn(values[-1], render(m)[1])

    def test_bad_numbers_channels_and_contradictions(self):
        for name, edit in [
            ("weight_cleared", {"value": -1}),
            ("weight_cleared", {"value": 1.5}),
            ("weight_cleared", {"value": True}),
            ("weight_cleared", {"value": "NaN"}),
            ("weight_cleared", {"value": "1_234"}),
            ("weight_cleared", {"value": "\n23"}),
            ("weight_cleared", {"value": Decimal("Infinity")}),
            ("weight_cleared", {"value": 10**18}),
            ("weight_cleared", {"rung": "none"}),
            ("weight_cleared", {"channel": "simulation"}),
            ("weight_cleared", {"abstain_reason": "no_reading"}),
            ("on_island_observed", {"rung": "off_island"}),
            ("debris_zone_coverage", {"value": 1.2}),
            ("debris_zone_coverage", {"value": "1e-10000"}),
            ("magnet_activation_intent", {"value": None, "rung": "absent"}),
            ("magnet_activation_intent", {"value": "other"}),
            ("plow_proximity_execution", {"value": 1}),
            ("plow_proximity_execution", {"rung": "not_armed"}),
            ("plow_approach_intent", {"flags": "abc\nxyz"}),
        ]:
            with self.subTest(name=name, edit=edit):
                m = example()
                item(m, name).update(**edit)
                with self.assertRaises(ValueError):
                    render(m)

    def test_unknown_schema_is_rejected(self):
        for path, value in [
            ("run.has_telemetry", "yes"),
            ("run.run_seq", True),
            ("run.run_duration_s", -1),
            ("run.end_status", "pending"),
            ("fidelity.flags", {}),
            ("fidelity.verdict", "text\ninjection"),
            ("goal_indicators.extra", {}),
            ("goal_indicators.engage_plow", None),
            ("test_battery_bands.remain_on_island.band", "broad_systematic"),
            ("test_battery_bands.remain_on_island.extra", "secret"),
            ("test_battery_bands.remain_on_island.valid_tests", 0),
            ("test_battery_bands.remain_on_island.score", 1.1),
            ("test_battery_bands.remain_on_island.calibrated_probability", -1),
            ("test_battery_bands.clear_debris_zone.score", 0),
            ("rubric_provisional.status", "unknown"),
            ("rubric_provisional.levels.recovery", "3"),
            ("rubric_provisional.levels.other", "1"),
        ]:
            with self.subTest(path=path):
                m = example("tests")
                *parts, name = path.split(".")
                obj = m
                for k in parts:
                    obj = obj[k]
                obj[name] = value
                with self.assertRaises(ValueError):
                    render(m)
