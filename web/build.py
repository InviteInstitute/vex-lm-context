"""Build a static comparison from fictional examples."""

import argparse
import json
import re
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
    "fonts/hanken-grotesk.woff2",
    "fonts/OFL.txt",
)
FORMATS = {
    "original": ("Original JSON", "model_output"),
    "minified": ("Minified JSON", "lm_minified"),
    "readable": ("Readable", "lm_readable"),
    "evidence": ("Evidence summary", "lm_evidence"),
}


def template(name):
    return Template((HERE / name).read_text(encoding="utf-8"))


def fields(case):
    raw = json.dumps(example(case), indent=2)
    readable, evidence = render(parse_model(raw))
    return dict(
        original=raw, minified=minify(raw), readable=readable, evidence=evidence
    )


def highlight(name, text):
    """Emphasize labels without changing the text readers copy."""
    safe = escape(text, quote=False)
    if name in ("original", "minified"):
        return re.sub(r'"[a-z_]+"(?=:)', r"<strong>\g<0></strong>", safe)
    if name == "readable":
        return re.sub(r"(?m)^[A-Z][^:\n]*:?", r"<strong>\g<0></strong>", safe)
    return re.sub(r"(?m)^[A-Z][^:\n.]*:", r"<strong>\g<0></strong>", safe)


def panel(side, selected, base, maximum):
    formats = []
    for name, (label, column) in FORMATS.items():
        state = " selected" if name == selected else ""
        formats.append(
            f'<option value="{name}" data-column="{column}"{state}>{label}</option>'
        )
    size = len(base[selected].encode())
    label, column = FORMATS[selected]
    return template("panel.html").substitute(
        side=side,
        view=selected,
        formats="".join(formats),
        label=label,
        column=column,
        size=f"{size:,}",
        bytes=size,
        maximum=maximum,
        output=highlight(selected, base[selected]),
    )


def home():
    options, examples = [], []
    for case, title in CASES.items():
        options.append(f'<option value="{case}">{escape(title)}</option>')
        output = "".join(
            f'<pre data-view="{name}" data-bytes="{len(text.encode())}">{highlight(name, text)}</pre>'
            for name, text in fields(case).items()
        )
        examples.append(f'<template id="case-{case}">{output}</template>')

    base = fields("gap")
    maximum = max(len(base[name].encode()) for name in ("readable", "evidence"))
    panels = panel("First", "readable", base, maximum) + panel(
        "Second", "evidence", base, maximum
    )
    return template("base.html").substitute(
        repo=REPO, options="".join(options), panels=panels, examples="\n".join(examples)
    )


def build(destination: Path):
    """Require a new output directory so old or unrelated files cannot be served."""
    destination.mkdir(parents=True, exist_ok=False)
    for asset in ASSETS:
        target = destination / asset
        target.parent.mkdir(exist_ok=True)
        copyfile(HERE / asset, target)
    (destination / "index.html").write_text(home(), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    build(parser.parse_args().output)
