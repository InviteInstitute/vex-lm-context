"""Measure isolated fields locally, without loading a language model."""

import csv
from collections.abc import Callable
from pathlib import Path

from .records import minify, read_header, records


def byte_length(text: str) -> int:
    return len(text.encode("utf-8"))


def measure(
    source: str | Path, size: Callable[[str], int] = byte_length
) -> tuple[int, dict[str, int]]:
    """Return the number of rows and total lengths for four recomputed fields.

    The default unit is UTF-8 bytes. Supply a local token counter for model-specific
    lengths. No chat wrapper, prompt or special tokens are added by this function.
    """
    totals = dict.fromkeys(
        ("model_output", "lm_minified", "lm_readable", "lm_evidence"), 0
    )
    count = 0
    with Path(source).open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, strict=True)
        header = read_header(reader)
        for row, _, views in records(reader, header):
            original = row["model_output"]
            for name, field in zip(
                totals, (original, minify(original), *views), strict=True
            ):
                totals[name] += size(field)
            count += 1
    return count, totals


def token_counter(path: Path) -> Callable[[str], int]:
    """Use only a local tokenizer file. Never look up a model name."""
    try:
        from tokenizers import Tokenizer
    except ImportError:
        raise ValueError(
            "install the optional tokenizers package to count tokens"
        ) from None
    try:
        tokenizer = Tokenizer.from_file(str(path))
        if hasattr(tokenizer, "compile"):
            # The 1.x builder snapshots its settings when compiled.
            tokenizer.truncation = None
            tokenizer.padding = None
            tokenizer = tokenizer.compile()
        else:
            tokenizer.no_truncation()
            tokenizer.no_padding()
    except Exception:
        raise ValueError("cannot load the local tokenizer file") from None

    def count(text):
        return len(tokenizer.encode(text, add_special_tokens=False).ids)

    return count
