"""Command line interface for local conversion and optional experiments."""

import argparse
import csv
import json
from pathlib import Path

from .examples import CASES, example, write_examples
from .formats import render
from .measure import byte_length, measure, token_counter
from .pilot import DEFAULT_VIEWS, VIEWS, pilot, review
from .records import convert, minify


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="vex-lm-context",
        description="Process VEX Castle Crasher+ Day 1 learner model exports locally.",
    )
    commands = root.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="inspect invented examples")
    demo.add_argument("case", choices=CASES, nargs="?", default="gap")
    output = demo.add_mutually_exclusive_group()
    output.add_argument(
        "--view",
        choices=("original", "minified", "readable", "evidence"),
        help="print one field",
    )
    output.add_argument("--csv", type=Path, help="write all examples to a new CSV")
    conversion = commands.add_parser("convert", help="add lm_readable and lm_evidence")
    conversion.add_argument(
        "--experimental",
        action="store_true",
        help="also write minified JSON, question-aware text, review and tutor input",
    )
    counts = commands.add_parser("measure", help="count bytes or tokens locally")
    counts.add_argument("source", type=Path)
    counts.add_argument(
        "--tokenizer", type=Path, help="local tokenizer.json file (requires tokenizers)"
    )
    trial = commands.add_parser(
        "pilot", help="plan prompts offline or request local replies"
    )
    trial.add_argument(
        "--views",
        choices=VIEWS,
        default=DEFAULT_VIEWS,
        nargs="+",
        help="conditions to include",
    )
    trial.add_argument(
        "--limit",
        type=int,
        default=1,
        help="number of consecutive input rows, starting at the first (default 1)",
    )
    trial.add_argument(
        "--port",
        type=int,
        help="send prompts to an approved server on 127.0.0.1 (requires --model)",
    )
    trial.add_argument("--model", help="local model name (requires --port)")
    comparison = commands.add_parser(
        "review", help="turn a private pilot file into offline HTML"
    )
    for sub in (conversion, trial, comparison):
        sub.add_argument("source", type=Path)
        sub.add_argument("destination", type=Path, help="new file, must not exist")
    return root


def run(args):
    if args.command == "demo":
        if args.csv:
            if args.case != "gap":
                raise ValueError("--csv writes all cases, omit the case name")
            write_examples(args.csv)
            print(f"Wrote {len(CASES)} fictional examples.")
        else:
            model = example(args.case)
            original = json.dumps(model, indent=2)
            readable, evidence = render(model)
            if args.view:
                print(
                    {
                        "original": original,
                        "minified": minify(original),
                        "readable": readable,
                        "evidence": evidence,
                    }[args.view]
                )
            else:
                print(
                    f"Fictional example · {CASES[args.case]}\n\nlm_readable\n{readable}\n\nlm_evidence\n{evidence}"
                )
    elif args.command == "convert":
        n = convert(args.source, args.destination, experimental=args.experimental)
        print(f"Converted {n} rows. Keep the output private.")
    elif args.command == "measure":
        counter = token_counter(args.tokenizer) if args.tokenizer else byte_length
        unit = "tokens" if args.tokenizer else "UTF-8 bytes"
        n, totals = measure(args.source, counter)
        print(f"{n} rows, {unit} per field, no prompt wrapper")
        print(f"{'Field':16} {'Total':>12} {'Mean':>12} {'vs original':>13}")
        for name, total in totals.items():
            original = totals["model_output"]
            percent = f"{total / original - 1:+.1%}" if original else "n/a"
            print(f"{name:16} {total:>12} {total / n:>12.1f} {percent:>13}")
    elif args.command == "pilot":
        n = pilot(
            args.source,
            args.destination,
            selected=args.views,
            limit=args.limit,
            port=args.port,
            model_name=args.model,
        )
        print(
            f"Saved {n} private "
            + ("responses." if args.port else "prompts. No requests made.")
        )
    elif args.command == "review":
        review(args.source, args.destination)
        print("Wrote private HTML for local review.")


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        run(args)
    except FileExistsError:
        cli.error("destination exists, choose a new file")
    except (UnicodeError, csv.Error):
        cli.error("check UTF-8 encoding, CSV quoting and field size")
    except OSError:
        cli.error(
            "cannot read or write file, check paths, permissions and hard link support"
        )
    except ValueError as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
