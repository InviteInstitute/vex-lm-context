"""Build static pages from an explicit file list and the fictional example factory."""

import argparse
import json
import posixpath
import re
from html import escape
from pathlib import Path
from shutil import copyfile
from string import Template

import markdown

from vex_lm_context import minify, parse_model, render
from vex_lm_context.examples import CASES, example

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = "https://github.com/InviteInstitute/vex-lm-context"
PAGES = {
    "quickstart": ("Quickstart", "docs/quickstart.md"),
    "reference": ("Input reference", "docs/reference.md"),
    "evidence": ("Evidence rules", "docs/decisions/001-evidence.md"),
    "experiments": ("Experiments", "docs/experiments.md"),
    "privacy": ("Privacy", "SECURITY.md"),
}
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
        "Full source, including identifiers and metadata.",
    ),
    "minified": (
        "Minified JSON",
        "lm_minified",
        "All values and identifiers remain. Only whitespace outside strings changes.",
    ),
    "readable": (
        "Readable",
        "lm_readable",
        "Eight indicators grouped by source, with units, flags and provisional levels.",
    ),
    "evidence": (
        "Evidence",
        "lm_evidence",
        "Recorded facts first. Goal arithmetic and replay limits are explicit.",
    ),
}
NOTES = {
    "gap": "Subtract the recorded weight from 2,000 kg. The simulated path never enters that calculation.",
    "zero": "The run measured zero. A 2,000 kg shortfall is supported.",
    "missing": "The score is absent. The same simulated path cannot supply a missing weight.",
    "exact": "The source still says initial_goal. Exactly 2,000 kg meets the main goal.",
    "challenge": "Exactly 2,500 kg reaches both targets. The source calls this band secondary_goal.",
    "partial": "A last reading survives, but without an end event there is no final score.",
    "conflict": "The replay ends off the island. The recorded endpoint takes priority in the summary.",
    "withheld": "A warning about synthetic movement suppresses the replay. The score and code remain.",
    "tests": "Separate trials have reduced certainty. They do not change the recorded run.",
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
        options="\n".join(options),
        examples="\n".join(examples),
        controls="".join(controls),
        note=NOTES["gap"],
        field=FORMATS["evidence"][1],
        info=FORMATS["evidence"][2],
        first=escape(base["evidence"]),
        size=f"{len(base['evidence'].encode()):,}",
    )


def guide(slug, source):
    paths = {value[1]: key for key, value in PAGES.items()}

    def relative(match):
        href = match[1]
        if href.startswith(("https://", "#")):
            return match[0]
        file, sep, anchor = href.partition("#")
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(source), file))
        return f'href="{paths[dest]}.html{sep}{anchor}"'

    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc"],
        extension_configs={"toc": {"toc_depth": "2"}},
    )
    body = md.convert((ROOT / source).read_text(encoding="utf-8"))
    body = re.sub(r'href="([^"]+)"', relative, body)

    # Give long tables their own named scroll region for keyboard users.
    def table(match):
        text = match[0].replace("<th>", '<th scope="col">')
        first = " and ".join(re.findall(r"<th [^>]*>(.*?)</th>", text)[:2])
        return f'<div class="table" role="region" aria-label="Table by {first.lower()}" tabindex="0">{text}</div>'

    body = re.sub(r"<table>.*?</table>", table, body, flags=re.S).replace(r"\|", "|")
    items = list(PAGES)
    next_page = items[(items.index(slug) + 1) % len(items)]
    return template("guide.html").substitute(
        toc=md.toc,
        body=body,
        source=f"{REPO}/blob/main/{source}",
        next_page=next_page,
        next_title=PAGES[next_page][0],
    )


def build(destination: Path):
    """Require a new output directory so old or unrelated files cannot be served."""
    destination.mkdir(parents=True, exist_ok=False)
    for asset in ASSETS:
        target = destination / asset
        target.parent.mkdir(exist_ok=True)
        copyfile(HERE / asset, target)
    shell = template("base.html")
    links = {
        "index": "Compare",
        **{k: v[0] for k, v in PAGES.items() if k != "privacy"},
    }
    for slug in ("index", *PAGES):
        nav = []
        for name, label in links.items():
            current = ' aria-current="page"' if slug == name else ""
            href = "index.html#compare" if name == "index" else name + ".html"
            nav.append(f'<a href="{href}"{current}>{label}</a>')
        if slug == "index":
            title = "VEX LM Context"
            content = home()
            script = '<script src="compare.js" defer></script>'
        else:
            title = PAGES[slug][0] + " | VEX LM Context"
            content = guide(slug, PAGES[slug][1])
            script = ""
        html = shell.substitute(
            title=title, nav="\n".join(nav), repo=REPO, main=content, script=script
        )
        (destination / (slug + ".html")).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    build(parser.parse_args().output)
