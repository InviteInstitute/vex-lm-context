# Quickstart

Convert nine fictional runs and check both output columns. You need no study data, model or API key.

## Run the example

Use Git and Python 3.10 or later. If your system uses another Python command, replace `python3` with `python` or `py -3`.

```sh
git clone https://github.com/InviteInstitute/vex-lm-context.git
cd vex-lm-context
python3 -m vex_lm_context demo
```

The readable view groups eight indicators by source. The evidence view reports 1,847 kg cleared and a 153 kg gap. Compare three scores.

```sh
python3 -m vex_lm_context demo zero --view evidence
python3 -m vex_lm_context demo missing --view evidence
python3 -m vex_lm_context demo exact --view readable
python3 -m vex_lm_context demo exact --view evidence
```

A recorded zero gives a 2,000 kg gap. With a missing score, the gap is unknown. Exactly 2,000 kg meets the goal even though the original band still says `initial_goal`.

`demo` accepts `gap`, `zero`, `missing`, `exact`, `challenge`, `partial`, `conflict`, `withheld` or `tests`. Pass `--view original` to inspect the full example or `--view minified` to preserve every JSON value in less space.

## Write and check a CSV

Use a directory outside the clone. These shell commands work on macOS and Linux.

```sh
work=$(mktemp -d)
python3 -m vex_lm_context demo --csv "$work/example.csv"
python3 -m vex_lm_context convert "$work/example.csv" "$work/views.csv"
python3 -m vex_lm_context measure "$work/views.csv"
printf '%s\n' "$work"
```

In PowerShell, use a fresh folder and the same subcommands.

```powershell
$work = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid()))
py -3 -m vex_lm_context demo --csv "$work/example.csv"
py -3 -m vex_lm_context convert "$work/example.csv" "$work/views.csv"
py -3 -m vex_lm_context measure "$work/views.csv"
```

Check that `views.csv` has nine data rows and ends with `lm_readable` and `lm_evidence`. Both columns contain line breaks within cells. Use a CSV parser or enable text wrap in a spreadsheet.

The table shows UTF-8 bytes unless you supply a [local tokenizer](experiments.md#measure-length).

To install the command, run `python3 -m pip install .` in a virtual environment. Then run `vex-lm-context demo`. The installer may download build tools. You can skip installation if you run Python from the clone.

## Convert your own export

**Keep both files private.** The output retains identifiers and other source fields. Keep real questions, code, prompts, replies and outputs out of Git. If cells may contain formulas, use a CSV parser or import all columns as text.

Check the [Day 1 schema](reference.md). Choose a new filename on a filesystem that supports hard links.

```sh
python3 -m vex_lm_context convert "/private/path/source.csv" "/private/path/views.csv"
```

The converter checks the day and five identifiers. It preserves row order and all values except the two columns it refreshes.

The output uses UTF-8, standard CSV quotes and CRLF line endings. The converter omits any input byte order mark. Quotes and line endings can change without affecting cell values.

The converter writes a temporary file in the output directory. After all rows pass, it creates the final file with a hard link. Errors leave the source and existing files intact. A forced shutdown can leave a temporary file behind.

## Call the Python API

```python
import json
from vex_lm_context import minify, parse_model, render
from vex_lm_context.examples import example

raw = json.dumps(example("conflict"), indent=2)
model = parse_model(raw)
readable, evidence = render(model)

assert "on_island_sim: off_island" in readable
assert "Recorded finish: on the island" in evidence
assert parse_model(minify(raw)) == model
```

| Call | Return value and checks |
| --- | --- |
| `parse_model(text)` | Decode a JSON object, preserve decimals and reject duplicate keys and nonfinite literals. |
| `minify(text)` | Validate the JSON object and remove only whitespace outside strings. |
| `render(model)` | Check the Day 1 measurement profile and return `(readable, evidence)`. This call has no CSV columns to check against the run. |
| `convert(source, destination)` | Check the CSV join, render every row and return the record count. Accept paths as strings or `Path` objects. |
| `convert(source, destination, experimental=True)` | Also require `question` and `code` and append the [experimental fields](experiments.md#question-aware-views). |

Invalid rows raise `ValueError`. Malformed CSV raises `csv.Error`. File errors include `FileExistsError`. The CLI writes errors to standard error and exits with status 2.

## Troubleshoot

| Message | What to check |
| --- | --- |
| `data row N` | Count records after the header, starting at 1. Quoted newlines count as part of the same record. |
| `missing or mismatched …` | Match the outer CSV cell to `model_output.run` exactly. Check joins, leading zeros and spreadsheet rounding. |
| `duplicate run ID` | Supply one row per run. Keep repeated questions in a separate table and join them later. |
| `unexpected goal groups` or `unexpected strategy rubric` | Verify the export version. Do not replace absent fields with zeroes to make the file pass. |
| `weight and Day 1 band disagree` | Check the band definitions in the [reference](reference.md#weight-and-goals). |
| `destination exists` | Supply a fresh filename, even on a repeat conversion. |
| `check UTF-8 encoding, CSV quoting and field size` | Check file encoding, double any quotes inside a quoted field, and inspect the Python CSV field size limit. |
| `cannot read or write file` | Check the source, destination directory, permissions, free space and hard link support. |

If a failure persists, reproduce it with `example()` and change only the relevant synthetic field. Never attach a real data row to a public issue.
