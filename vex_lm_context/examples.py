"""Handmade teaching examples. Every case starts from the same fictional run."""

import csv
import json
from pathlib import Path

from .records import new_output
from .schema import FEATURES, weight_rung

# Each variant isolates a decision that changes how evidence can be interpreted.
CASES = {
    "gap": "Below the goal",
    "zero": "Measured zero",
    "missing": "Missing score",
    "exact": "Exactly at goal",
    "challenge": "Challenge needs three runs",
    "partial": "No end event",
    "conflict": "Island disagreement",
    "withheld": "Unreliable replay",
    "tests": "Separate tests",
}


def _item(channel, value, rung, *, reason=None, flags=None):
    return {
        "channel": channel,
        "value": value,
        "rung": rung,
        "abstain_reason": reason,
        "flags": flags,
    }


def example(case: str = "gap") -> dict:
    """Construct a fresh fictional model object for a named example."""
    if case not in CASES:
        raise ValueError("unknown example")
    weight = {"zero": 0, "missing": None, "exact": 2000, "challenge": 2500}.get(
        case, 1847
    )
    run = {
        "run_id": f"fiction-{case}",
        "student": "EXAMPLE",
        "session": "PRACTICE",
        "run_seq": 1,
        "student_run_seq": 1,
        "end_status": "no_end_recorded" if case == "partial" else "ended",
        "run_duration_s": 12.75,
        "has_telemetry": True,
    }
    goals = {
        "playground_engagement": {
            "robot_moved": _item("outcome", 386.42, "moved"),
        },
        "engage_plow": {
            "magnet_activation_intent": _item("code", "boost|magnet", "boost"),
            "plow_approach_intent": _item("simulation", 126, "reached"),
            "plow_proximity_execution": _item("simulation", -8.5, "attach_estimated"),
        },
        "clear_debris_zone": {
            "weight_cleared": _item("outcome", None, None, reason="no_reading")
            if weight is None
            else _item("outcome", weight, weight_rung(weight)),
            "debris_zone_coverage": _item("simulation", 0.1385, "meaningful"),
        },
        "remain_on_island": {
            "on_island_observed": _item("outcome", "on_island", "on_island"),
            "on_island_sim": _item("simulation", "on_island", "on_island"),
        },
    }
    fidelity = {"verdict": "agree", "flags": None}
    if case == "conflict":
        goals["remain_on_island"]["on_island_sim"] = _item(
            "simulation", "off_island", "off_island"
        )
        fidelity["verdict"] = "edge_slip"
    if case == "withheld":
        fidelity["flags"] = "fabricated_motion"
    bands = {
        name: {"band": None, "reason": "not_tested"}
        for name in ("clear_debris_zone", "remain_on_island")
    }
    if case == "tests":
        bands["remain_on_island"] = {
            "band": "condition_dependent",
            "score": 0.5,
            "valid_tests": 2,
            "abstained_tests": 3,
            "certainty": "reduced",
            "demotions": "sparse_evidence",
            "band_flags": None,
        }
    return {
        "run": run,
        "goal_indicators": goals,
        "fidelity": fidelity,
        "test_battery_bands": bands,
        "rubric_provisional": {
            "status": "provisional_stage2E",
            "levels": {**dict.fromkeys(FEATURES, "0"), "control_structure": "1"},
        },
    }


def write_examples(destination: str | Path) -> None:
    """Create a new CSV of fictional cases, ready for conversion."""
    with new_output(Path(destination)) as fp:
        keys = [
            "day",
            "run_id",
            "student",
            "session",
            "run_seq",
            "student_run_seq",
            "model_output",
            "question",
            "code",
        ]
        writer = csv.DictWriter(fp, keys, extrasaction="ignore")
        writer.writeheader()
        for i, case in enumerate(CASES, 1):
            model = example(case)
            run = model["run"]
            run["run_seq"] = run["student_run_seq"] = i
            writer.writerow(
                {
                    **run,
                    "day": "Day 1",
                    "model_output": json.dumps(model, indent=2),
                    "question": {
                        "conflict": "Where did my robot finish relative to the island?",
                        "withheld": "Could my magnet have picked up the plow?",
                        "tests": "Was my robot consistent across runs?",
                        "challenge": "Did this attempt meet the optional challenge?",
                    }.get(case, "Did this attempt meet the main goal?"),
                    "code": "repeat 3\n  activate magnet\n  move forward\nend",
                }
            )
