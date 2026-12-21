"""Validate the fixed Day 1 profile before using any of its measurements."""

import re
from decimal import Decimal, InvalidOperation

INDICATORS = {
    "playground_engagement": ("robot_moved",),
    "engage_plow": (
        "magnet_activation_intent",
        "plow_approach_intent",
        "plow_proximity_execution",
    ),
    "clear_debris_zone": ("weight_cleared", "debris_zone_coverage"),
    "remain_on_island": ("on_island_observed", "on_island_sim"),
}
# Positive, provisional descriptions from goal_strategy/docs/EVIDENCE_MODEL.md.
# Zero and abstention stay distinct in the readable view. Neither warrants advice.
FEATURES = {
    "environmental_feedback": (
        "state-dependent response",
        "repeated feedback responses",
    ),
    "control_structure": (
        "repetition",
        "state-dependent control",
        "coordinated control structures",
    ),
    "spatial_motion": ("specific fixed movements", "state-dependent movement"),
    "representation": ("reusable structure", "reuse or parameterization"),
    "task_state_regulation": ("task-triggered transition", "repeated task transitions"),
    "recovery": ("correction and reassessment", "recovery across test conditions"),
}
ISLAND = {"on_island": "on", "off_island": "off"}

GOAL = 2000
CHALLENGE = f"clear at least {GOAL} kg three times in a row"
TOKEN = re.compile(r"[A-Za-z0-9_./-]{1,128}")
NUMERIC = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    """Only allow short machine labels in fields echoed into a view."""
    if value is not None:
        require(isinstance(value, str) and TOKEN.fullmatch(value), "invalid label")


def number(value, low=0, high=None):
    token = str(value)
    require(len(token) <= 96 and NUMERIC.fullmatch(token), "invalid number")
    try:
        x = Decimal(token)
    except InvalidOperation:
        raise ValueError("invalid number") from None
    require(
        x.is_finite() and x.copy_abs() < 10**18 and x.as_tuple().exponent >= -100,
        "invalid numeric magnitude",
    )
    require(low is None or x >= low, "value below range")
    require(high is None or x <= high, "value above range")
    return x


def count(value):
    require(re.fullmatch(r"[0-9]{1,18}", str(value)), "invalid count")
    return int(value)


def flags(item):
    value = item["flags"]
    if value is None or value == "":
        return set()
    require(isinstance(value, str) and len(value) <= 4096, "invalid flags")
    tokens = set(value.split(";"))
    for token in tokens:
        label(token)
    return tokens


def weight_rung(kg):
    if kg == 0:
        return "none"
    if kg <= GOAL:
        return "initial_goal"
    if kg <= 2500:
        return "secondary_goal"
    if kg < 4000:
        return "high_goal"
    return "advanced_goal"


def telemetry(run):
    v = run["has_telemetry"]
    if isinstance(v, bool):
        return v
    require(
        isinstance(v, str) and v.lower() in ("true", "false"), "invalid telemetry flag"
    )
    return v.lower() == "true"


def indicators(model):
    run = model["run"]
    for key in ("run_seq", "student_run_seq"):
        count(run[key])
    require(run["end_status"] in ("ended", "no_end_recorded"), "unexpected end status")
    telemetry(run)
    if run["run_duration_s"] is not None:
        number(run["run_duration_s"])
    label(model["fidelity"]["verdict"])
    flags(model["fidelity"])
    groups = model["goal_indicators"]
    require(groups.keys() == INDICATORS.keys(), "unexpected goal groups")
    items = {}
    for group, names in INDICATORS.items():
        require(
            set(groups[group]) == set(names), f"unexpected indicators under {group}"
        )
        for name in names:
            item = groups[group][name]
            check_indicator(name, item)
            items[name] = item
    if items["magnet_activation_intent"]["rung"] == "absent":
        require(
            items["plow_proximity_execution"]["rung"] in (None, "not_armed"),
            "active magnet with no magnet code",
        )
    return items


def check_indicator(name, item):
    flags(item)
    label(item["abstain_reason"])
    label(item.get("rung_scheme"))
    v, rung, source = item["value"], item["rung"], item["channel"]
    expected = "simulation"
    if name in ("weight_cleared", "on_island_observed"):
        expected = "outcome"
    elif name == "magnet_activation_intent":
        expected = "code"
    require(
        source == expected or (name == "robot_moved" and source == "outcome"),
        f"{name} source mismatch",
    )
    if item["abstain_reason"]:
        require(v is None and rung is None, f"{name} both populated and abstained")
    elif name.startswith("on_island"):
        require(v in ISLAND and rung == v, f"invalid {name}")
    elif name == "magnet_activation_intent":
        require(
            (rung == "absent" and v is None)
            or (rung == "boost" and v in ("boost|magnet", "boost|drop|magnet")),
            "unknown magnet state",
        )
    elif name == "plow_proximity_execution":
        if rung == "not_armed":
            require(v is None, "magnet inactive with contact margin")
        else:
            margin = number(v, low=None)
            require(
                rung == ("attach_estimated" if margin <= 0 else "armed_never_close"),
                "inconsistent contact margin",
            )
    else:
        x = number(v, high=1 if name == "debris_zone_coverage" else None)
        if name == "robot_moved":
            require(
                rung == ("moved" if x >= 100 else "stationary"),
                "inconsistent displacement label",
            )
        if name == "debris_zone_coverage":
            expected = ("negligible", "some", "meaningful", "systematic")[
                sum(x >= Decimal(edge) for edge in ("0.05", "0.1", "0.2"))
            ]
            require(rung == expected, "inconsistent coverage label")
        if name == "plow_approach_intent":
            expected = ("reached", "near", "approached", "never_close")[
                sum(x > edge for edge in (190, 380, 570))
            ]
            require(rung == expected, "inconsistent approach label")
        if name == "weight_cleared":
            require(x == int(x), "expected integral recorded kilograms")
            require(rung == weight_rung(x), "weight and Day 1 band disagree")
