# Quickstart

Start with a fictional run. You can see both views, convert a file, and check the output without a model, API key or study export.

## Run the example

You need Git and Python 3.10 or newer. Use `python` or `py -3` if that is how your system starts Python 3. Run these commands in a shell.

```sh
git clone https://github.com/InviteInstitute/vex-lm-context.git
cd vex-lm-context
python3 -m vex_lm_context demo
```

The first block groups eight indicators by source. The second block starts with 1,847 kg cleared and a 153 kg gap to the goal. Try changing just the score.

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

Expect nine fictional rows. `views.csv` ends with `lm_readable` and `lm_evidence`. Each is one cell with embedded newlines. Turn on text wrapping or use a CSV parser. Splitting the file on newlines breaks rows. The length table reports UTF-8 bytes unless you supply a [local tokenizer](experiments.md#measure-length).

For an optional installed command, run `python3 -m pip install .` in a virtual environment, then `vex-lm-context demo`. An installer may download the build backend. Running from a clone skips that step.

## Convert your own export

Keep the input and output in approved private storage. The converter expects the [Day 1 schema](reference.md). Use an unused destination name.

```sh
python3 -m vex_lm_context convert "/private/path/source.csv" "/private/path/views.csv"
```

The converter checks the day and five identifying fields before rendering. It preserves row order and every original cell except existing copies of the two reserved columns. It writes UTF-8 CSV with standard quoting and CRLF record endings. A byte order mark on the input is accepted and omitted on output. Line endings or quoting can change without changing the parsed values.

The writer streams into a temporary file in the destination directory. After every row passes it creates the requested name using a hard link. An error leaves the source and any existing destination alone. Use a filesystem with hard link support. An abrupt process kill can leave a private temporary file behind.

**Conversion preserves private fields.** Keep real questions, code, identifiers, prompts, replies and all output files out of Git. If the source may contain formulas, use a CSV parser or import all columns as text in a spreadsheet.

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

The API raises `ValueError` for model and row validation failures, `csv.Error` for malformed CSV, and filesystem exceptions such as `FileExistsError` for file operations. The CLI reports errors on standard error and exits with status 2.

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
