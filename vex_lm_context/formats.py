"""Render the same learner model record in two forms without any model calls."""

from decimal import Context, Decimal, DecimalException, localcontext

from .schema import (
    CHALLENGE,
    FEATURES,
    GOAL,
    ISLAND,
    count,
    flags,
    indicators,
    number,
    require,
    telemetry,
)
from .schema import label as check_label

LIMITS = {
    "time_budget_exhausted": "time limit",
    "execution_budget_exhausted": "execution limit",
    "sensor_reading_stale": "stale sensor readings",
    "duration_imputed": "estimated duration",
    "attachment_boundary_marginal": "borderline plow contact",
    "wait_until_unmet": "wait condition unmet",
    "nondeterministic_variable": "variable may change",
    "debris_bracket_divergent": "debris estimates diverged",
}
UNRELIABLE = {
    "fabricated_motion": "synthetic movement",
    "nonfinite_numeric_clamped": "invalid numeric input",
    "evidence_post_sim_exit": "evidence after simulated exit",
}
VERDICTS = {
    "agree": "",
    None: "",
    "stopped": "early stop",
    "edge_slip": "edge slip possible",
    "override": "boundary estimate overridden",
    "nondeterministic": "variable outcome",
    "edge_zone_possible": "possible edge effect",
    "sensor_uncertainty": "sensor uncertainty",
    "UNATTRIBUTED": "unexplained mismatch",
}
BANDS = {
    "broad_systematic": "broad clearing",
    "meaningful_multi_condition": "clearing across conditions",
    "narrow_inconsistent": "limited or inconsistent clearing",
    "little_no_capability": "little clearing",
    "boundary_safe": "higher boundary survival",
    "condition_dependent": "condition-dependent boundary survival",
    "boundary_unsafe": "low boundary survival",
}


def show(x, places=2):
    """Keep a tiny nonzero distance distinct from true zero."""
    if x == 0:
        return "0"
    if abs(x) < Decimal(1).scaleb(-places):
        return ("<" if x > 0 else ">-") + format(Decimal(1).scaleb(-places), "f")
    return format(x, f".{places}f").rstrip("0").rstrip(".")


def fields(record):
    return ", ".join(f"{k}={v}" for k, v in record.items() if v is not None)


def technical(name, item):
    v, rung = item["value"], item["rung"]
    if item["abstain_reason"]:
        return f"unknown ({item['abstain_reason']})"
    if name == "weight_cleared":
        return f"{int(number(v))} kg, " + fields(
            {"rung": rung, "rung_scheme": item.get("rung_scheme")}
        )
    if name.startswith("on_island") or v is None:
        return rung
    if name == "magnet_activation_intent":
        return f"{rung} ({v})"
    if name == "debris_zone_coverage":
        return f"{rung} ({show(number(v) * 100, 3)}% path coverage)"
    label = {
        "robot_moved": "net displacement",
        "plow_approach_intent": "closest approach",
        "plow_proximity_execution": "signed contact margin",
    }[name]
    return f"{rung} ({show(number(v, low=None), 3)} mm {label})"


def _readable(model, items):
    run = model["run"]
    meta = {
        key: run[key]
        for key in (
            "run_seq",
            "student_run_seq",
            "end_status",
            "run_duration_s",
            "has_telemetry",
        )
    }
    lines = ["Run: " + fields(meta)]
    for src, heading in (
        ("outcome", "Recorded outcomes"),
        ("code", "Code"),
        ("simulation", "Simulation estimates"),
    ):
        group = [(k, v) for k, v in items.items() if v["channel"] == src]
        common = set.intersection(*(flags(v) for _, v in group)) if group else set()
        lines.append(
            heading
            + (" [shared flags=" + ", ".join(sorted(common)) + "]" if common else "")
        )
        for name, item in group:
            extra = flags(item) - common
            suffix = " [flags=" + ", ".join(sorted(extra)) + "]" if extra else ""
            if (
                src == "outcome"
                and item["value"] is not None
                and outcome(item, telemetry(run)) is None
            ):
                suffix += " [unverified]"
            lines.append(f"  {name}: {technical(name, item)}{suffix}")
    fidelity = model["fidelity"]
    lines.append(
        "Fidelity: "
        + (fields({k: fidelity[k] for k in ("verdict", "flags")}) or "unavailable")
    )
    bands = model["test_battery_bands"]
    reasons = {b.get("reason") for b in bands.values()}
    if len(reasons) == 1 and None not in reasons:
        lines.append("Extra tests: " + reasons.pop())
    else:
        lines.append("Separate test results")
        for name in ("clear_debris_zone", "remain_on_island"):
            band = bands[name]
            lines.append(f"  {name}: " + fields({k: band[k] for k in sorted(band)}))
    rubric = model["rubric_provisional"]
    levels = rubric["levels"]
    lines.append(
        "Program strategies ("
        + rubric["status"]
        + "): "
        + fields({k: levels[k] for k in FEATURES})
    )
    return "\n".join(lines)


def outcome(item, has_data):
    if (
        has_data
        and item["channel"] == "outcome"
        and not (item["abstain_reason"] or flags(item))
    ):
        return item["value"]
    return None


def score(weight, complete):
    if weight is None:
        return "Cleared weight unknown. Do not assume zero."
    kg = int(number(weight))
    if not complete:
        return f"Last recorded weight {kg} kg. Final score unknown."
    if kg < GOAL:
        status = f"{GOAL - kg} kg short of the 2,000 kg goal"
    elif kg == GOAL:
        status = "met the 2,000 kg goal exactly"
    elif kg < CHALLENGE:
        status = "met the 2,000 kg goal"
    else:
        status = "met the 2,000 kg goal and the optional 2,500 kg challenge"
    return f"Day 1: recorded {kg} kg cleared, {status}."


def magnet_text(item):
    if item["abstain_reason"] or flags(item):
        return "Magnet code uncertain."
    if item["rung"] == "absent":
        return "No magnet boost in executable code."
    if "drop" in item["value"]:
        return "Code includes magnet boost and drop."
    return "Code includes magnet boost."


def simulation(items, fidelity, actual, topics=("plow", "coverage", "island")):
    # The replay cannot establish what happened in the recorded run.
    sims = [v for v in items.values() if v["channel"] == "simulation"]
    tags = flags(fidelity).union(*(flags(v) for v in sims))
    known = (
        set(LIMITS)
        | set(UNRELIABLE)
        | {"simulated_attainment", "simulated_fallback", "no_declared_intent"}
    )
    verdict = fidelity["verdict"]
    issues = [desc for flag, desc in UNRELIABLE.items() if flag in tags]
    if verdict == "UNATTRIBUTED":
        issues.append("unexplained mismatch")
    if tags - known or verdict not in VERDICTS:
        issues.append("unrecognized reliability warning")
    if issues:
        return ["Simulation estimates withheld (" + ", ".join(issues) + ")."]
    facts = []
    contact = items["plow_proximity_execution"]
    approach = items["plow_approach_intent"]
    approach_ok = not approach["abstain_reason"]
    if "plow" in topics and not contact["abstain_reason"]:
        if contact["rung"] == "attach_estimated":
            facts.append("Plow contact possible with boost active, pickup unverified")
        elif contact["rung"] == "armed_never_close":
            margin = show(number(contact["value"]), 1)
            prefix = (
                "Path approached the plow, but the "
                if approach_ok and approach["rung"] in {"reached", "near"}
                else "The "
            )
            facts.append(
                f"{prefix}active magnet missed the contact threshold by {margin} mm. Actual pickup unverified"
            )
        elif items["magnet_activation_intent"]["rung"] == "boost":
            facts.append("Magnet never active during simulation")
        elif approach_ok and approach["rung"] in {"reached", "near"}:
            facts.append("Approached plow with magnet off")
    elif "plow" in topics and approach_ok:
        facts.append("Plow contact unknown")
    zone = items["debris_zone_coverage"]
    if (
        "coverage" in topics
        and not zone["abstain_reason"]
        and "debris_bracket_divergent" not in tags
    ):
        facts.append(
            f"Path covered {show(number(zone['value']) * 100, 1)}% of the debris zone. Coverage cannot establish weight cleared"
        )
    sim = items["on_island_sim"]
    if "island" in topics and actual is None and not sim["abstain_reason"]:
        facts.append(f"Estimated endpoint {ISLAND[sim['value']]} the island")
    lines = []
    if facts:
        lines.append("Simulation only: " + ". ".join(facts) + ".")
    limits = [desc for flag, desc in LIMITS.items() if flag in tags]
    if verdict not in (None, "agree", "stopped"):
        limits.append(VERDICTS[verdict])
    if limits:
        lines.append("Simulation limits: " + ", ".join(limits) + ".")
    return lines


def separate_tests(bands):
    require(
        bands.keys() == {"clear_debris_zone", "remain_on_island"},
        "unexpected test groups",
    )
    results = []
    for key, label in (
        ("clear_debris_zone", "clearing"),
        ("remain_on_island", "boundary"),
    ):
        b = bands[key]
        require(
            b.keys()
            <= {
                "band",
                "reason",
                "valid_tests",
                "abstained_tests",
                "score",
                "certainty",
                "demotions",
                "band_flags",
                "calibrated_probability",
            },
            "unexpected test field",
        )
        for key_name in ("band", "reason", "certainty", "demotions", "band_flags"):
            check_label(b.get(key_name))
        band = b["band"]
        if band is None:
            require(
                b.get("reason")
                and all(b[k] is None for k in b.keys() - {"band", "reason"}),
                "missing test reason or conflicting score",
            )
            continue
        valid, skipped = count(b["valid_tests"]), count(b["abstained_tests"])
        if not valid:
            require(
                b["score"] is None
                and b.get("calibrated_probability") is None
                and band.startswith("U/")
                and len(band) > 2,
                "score without valid tests",
            )
            results.append(f"{label} unassessed (0 valid tests)")
            continue
        boundary = band in {"boundary_safe", "condition_dependent", "boundary_unsafe"}
        require(
            boundary == (key == "remain_on_island") and b.get("reason") is None,
            "test band does not match group",
        )
        number(b["score"], high=1)
        if b.get("calibrated_probability") is not None:
            number(b["calibrated_probability"], high=1)
        require(
            band in BANDS and b["certainty"] in ("full", "reduced"),
            "unknown test result",
        )
        detail = [f"{valid} valid"]
        if skipped:
            detail.append(f"{skipped} unscored")
        if b["certainty"] == "reduced":
            reason = {
                "sparse_evidence": "few trials",
                "budget_sensitive": "time-sensitive result",
            }.get(b.get("demotions"))
            detail.append("reduced certainty" + (" from " + reason if reason else ""))
        if b.get("band_flags"):
            detail.append(
                "test band and model disagree"
                if b["band_flags"] == "band_model_disagreement"
                else "flagged"
            )
        results.append(BANDS[band] + " (" + ", ".join(detail) + ")")
    return ["Separate tests: " + ", ".join(results) + "."] if results else []


def _summary(model, items):
    run = model["run"]
    telemetry_ok = telemetry(run)
    complete = run["end_status"] == "ended"
    weight = outcome(items["weight_cleared"], telemetry_ok)
    island = outcome(items["on_island_observed"], telemetry_ok)
    move = outcome(items["robot_moved"], telemetry_ok)
    lines = []
    if not complete:
        lines.append("No end event recorded. Completion unknown.")
    if model["fidelity"]["verdict"] == "stopped":
        lines.append("Run stopped early.")
    lines.append(score(weight, complete))
    if island is None and move is None:
        lines.append("Actual island status and displacement unknown.")
    elif island is None:
        lines.append("Actual island status unknown.")
    else:
        location = "Recorded finish" if complete else "Last recorded position"
        lines.append(f"{location}: {ISLAND[island]} the island.")
    if move is not None:
        lines.append(
            f"Recorded net displacement from start: {show(number(move), 1)} mm."
        )
    elif island is not None:
        lines.append("Actual displacement unknown.")
    lines.append(magnet_text(items["magnet_activation_intent"]))
    lines.extend(simulation(items, model["fidelity"], island))
    lines.extend(separate_tests(model["test_battery_bands"]))
    rubric = model["rubric_provisional"]
    require(
        rubric["status"] == "provisional_stage2E"
        and rubric["levels"].keys() == FEATURES.keys(),
        "unexpected strategy rubric",
    )
    features = []
    for key, descriptions in FEATURES.items():
        level = str(rubric["levels"][key])
        check_label(level)
        if level == "0" or (level.startswith("U/") and len(level) > 2):
            continue
        require(
            level in {str(i + 1) for i in range(len(descriptions))},
            f"unknown {key} level",
        )
        features.append(descriptions[int(level) - 1])
    if features:
        lines.append("Provisional program features: " + ", ".join(features) + ".")
    return "\n".join(lines)


def render(model: dict) -> tuple[str, str]:
    """Validate a decoded Day 1 model and return (readable, evidence).

    Raise ValueError for an unsupported schema or an inconsistent measurement.
    The surrounding CSV row, question and code are never inputs to this function.
    """
    try:
        with localcontext(Context(prec=112)):
            items = indicators(model)
            evidence = _summary(model, items)
            return _readable(model, items), evidence
    except (KeyError, TypeError, AttributeError, DecimalException, IndexError):
        raise ValueError("missing or invalid model field") from None
