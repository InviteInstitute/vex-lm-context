"""Strict JSON, row alignment and all-or-nothing CSV export."""

import csv
import json
import os
import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TextIO

from .formats import render
from .schema import require

IDS = ("run_id", "student", "session", "run_seq", "student_run_seq")
COLUMNS = ("lm_readable", "lm_evidence")
EXTRAS = ("lm_minified", "lm_focused", "pairing_review", "tutor_input")


def _unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def _invalid(_):
    raise ValueError("nonfinite JSON number")


def parse_model(text: str) -> dict:
    """Decode a JSON object with exact decimals. Use render() to check its schema."""
    try:
        obj = json.loads(
            text,
            object_pairs_hook=_unique,
            parse_float=Decimal,
            parse_constant=_invalid,
        )
    except (json.JSONDecodeError, RecursionError, InvalidOperation, TypeError):
        raise ValueError("malformed JSON object") from None
    require(isinstance(obj, dict), "expected a JSON object")
    return obj


# Match quoted strings first. Preserve every numeric spelling, escape and space
# inside a string, even where parsing and re-encoding would alter a large decimal.
_TOKENS = re.compile(r'"(?:[^"\\]|\\.)*"|[^" \t\r\n]+')


def minify(text: str) -> str:
    """Remove only JSON whitespace outside of strings. Retains all identifiers."""
    parse_model(text)
    return "".join(_TOKENS.findall(text))


@contextmanager
def new_output(path: Path) -> Iterator[TextIO]:
    """Publish a finished file atomically. Fail if the target already exists."""
    if os.path.lexists(path):
        raise FileExistsError("destination already exists")
    tmp = tempfile.NamedTemporaryFile(
        dir=path.parent, mode="w", encoding="utf-8", newline="", delete=False
    )
    try:
        with tmp:
            yield tmp
        # Same-directory hard link gives no-clobber semantics even if another
        # writer creates the destination after the existence check.
        os.link(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def read_header(reader, *, questions=False) -> list[str]:
    header = next(reader, [])
    require(header, "empty file")
    require(len(header) == len(set(header)), "duplicate column")
    required = {*IDS, "model_output", "day"}
    if questions:
        required.update(("question", "code"))
    require(
        required <= set(header),
        "missing columns " + ", ".join(sorted(required - set(header))),
    )
    return header


def records(reader, header):
    """Validate the join once for every workflow without printing any field values."""
    seen = set()
    for index, values in enumerate(reader, 1):
        try:
            require(len(values) == len(header), "unexpected column count")
            row = dict(zip(header, values, strict=True))
            require(row["day"] == "Day 1", "expected Day 1")
            require(row["run_id"] not in seen, "duplicate run ID")
            seen.add(row["run_id"])
            model = parse_model(row["model_output"])
            for key in IDS:
                val = model.get("run", {}).get(key)
                require(
                    type(val) in (int, str)
                    and row[key].strip()
                    and str(val) == row[key],
                    f"missing or mismatched {key}",
                )
            views = render(model)
        except AttributeError:
            raise ValueError(f"data row {index}: invalid run") from None
        except ValueError as error:
            raise ValueError(f"data row {index}: {error}") from None
        yield row, model, views
    require(seen, "no data rows")


def convert(
    source: str | Path, destination: str | Path, *, experimental: bool = False
) -> int:
    """Write a new UTF-8 CSV and return the record count.

    The default replaces only the two public view columns. With experimental=True,
    also compute minified JSON, focused evidence, a review notice and tutor input.
    Existing files are never overwritten. Invalid records raise ValueError.
    """
    columns = COLUMNS + EXTRAS if experimental else COLUMNS
    with (
        Path(source).open(encoding="utf-8-sig", newline="") as src,
        new_output(Path(destination)) as dst,
    ):
        reader = csv.reader(src, strict=True)
        header = read_header(reader, questions=experimental)
        base = [key for key in header if key not in columns]
        writer = csv.writer(dst)
        writer.writerow([*base, *columns])
        count = 0
        for row, model, views in records(reader, header):
            if experimental:
                from .focus import prepare

                pilot = prepare(model, row["question"], row["code"])
                views = (
                    *views,
                    minify(row["model_output"]),
                    pilot.evidence,
                    pilot.review,
                    pilot.prompt,
                )
            writer.writerow([*(row[k] for k in base), *views])
            count += 1
    return count
