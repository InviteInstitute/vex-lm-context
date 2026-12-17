"""Build one static page with fictional examples."""

import argparse
import json
from html import escape
from pathlib import Path
from shutil import copyfile
from string import Template

from vex_lm_context import minify, parse_model, render
from vex_lm_context.examples import CASES, example

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = "https://github.com/InviteInstitute/vex-lm-context"
ASSETS = (
    "style.css",
    "compare.js",
    "mark.svg",
    "rover.svg",
    "fonts/hanken-grotesk.woff2",
    "fonts/OFL.txt",
)
FORMATS = {
    "original": (
        "Original JSON",
        "model_output",
        "The original JSON includes identifiers and metadata.",
    ),
    "minified": (
        "Minified JSON",
        "lm_minified",
        "Only whitespace outside strings changes.",
    ),
    "readable": (
        "Readable",
        "lm_readable",
        "See all eight indicators by source, with units and flags.",
    ),
    "evidence": (
        "Evidence",
        "lm_evidence",
        "Check the score against the goal and see which estimates are uncertain.",
    ),
}
NOTES = {
    "gap": "The robot cleared 1,847 kg. It needed 153 kg more to reach 2,000 kg.",
    "zero": "The record shows 0 kg. The robot fell 2,000 kg short of the goal.",
    "missing": "The record has no score. The simulated path cannot tell us how much the robot cleared.",
    "exact": "At 2,000 kg, the robot met the main goal. The source label is initial_goal.",
    "challenge": "At 2,500 kg, the robot met both targets. The source label is secondary_goal.",
    "partial": "The last reading was 1,847 kg. Without an end event, the final score is unknown.",
    "conflict": "The replay ends off the island. The summary uses the recorded finish on the island.",
    "withheld": "The summary omits the replay because it includes synthetic movement. It keeps the score and code evidence.",
    "tests": "Only two of five trials gave valid results. The summary reports them separately from the run.",
}


def template(name):
    return Template((HERE / name).read_text(encoding="utf-8"))


def fields(case):
    raw = json.dumps(example(case), indent=2)
    readable, evidence = render(parse_model(raw))
    return dict(
        original=raw, minified=minify(raw), readable=readable, evidence=evidence
    )


def home():
    base = fields("gap")
    options = []
    examples = []
    controls = []
    for case, title in CASES.items():
        options.append(f'<option value="{case}">{escape(title)}</option>')
        output = "".join(
            f'<pre data-view="{name}" data-bytes="{len(text.encode())}">{escape(text)}</pre>'
            for name, text in fields(case).items()
        )
        examples.append(
            f'<template id="case-{case}"><p>{escape(NOTES[case])}</p>{output}</template>'
        )
    for name, (label, column, description) in FORMATS.items():
        size = len(base[name].encode())
        checked = " checked" if name == "evidence" else ""
        controls.append(f"""
        <label class="format">
          <input type="radio" name="view" value="{name}" data-field="{column}" data-info="{escape(description)}"{checked}>
          <span>{label}</span><span class="size">{size:,} B</span>
          <meter min="0" max="{len(base["original"].encode())}" value="{size}" aria-hidden="true"></meter>
        </label>""")
    return template("home.html").substitute(
        repo=REPO,
        options="\n".join(options),
        examples="\n".join(examples),
        controls="".join(controls),
        note=NOTES["gap"],
        field=FORMATS["evidence"][1],
        info=FORMATS["evidence"][2],
        first=escape(base["evidence"]),
        size=f"{len(base['evidence'].encode()):,}",
    )


def build(destination: Path):
    """Require a new output directory so old or unrelated files cannot be served."""
    destination.mkdir(parents=True, exist_ok=False)
    for asset in ASSETS:
        target = destination / asset
        target.parent.mkdir(exist_ok=True)
        copyfile(HERE / asset, target)
    html = template("base.html").substitute(repo=REPO, main=home())
    (destination / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    build(parser.parse_args().output)
