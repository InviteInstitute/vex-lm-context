# VEX LM Context

[Compare formats](https://inviteinstitute.github.io/vex-lm-context/) · [Quickstart](docs/quickstart.md) · [Input reference](docs/reference.md) · [Evidence rules](docs/decisions/001-evidence.md) · [Experiments](docs/experiments.md)

Turn a VEX VR Castle Crasher+ Day 1 learner model export into two text fields for a tutor. A Python function reads one `model_output` object at a time. It uses no language model, network service, question, student code column, previous reply or reference label.

The distinction matters at the goal boundary. A record can say `initial_goal` at **exactly 2,000 kg**. The readable view preserves that label. The evidence view checks the number and says the goal was met.

| View | What the tutor sees | When to use it |
| --- | --- | --- |
| `model_output` | Original JSON, including identifiers and metadata | Audit the source or look up a JSON path |
| `lm_minified` | The same JSON with whitespace removed outside strings | Isolate the effect of layout on length |
| `lm_readable` | All eight indicators grouped by recorded outcomes, code and simulation, with flags, test bands and provisional levels | Inspect the measurements and their sources |
| `lm_evidence` | Recorded results first, goal arithmetic, cautious replay statements and limits | Give a tutor a concise interpretation |

**The default CSV command adds only the last two columns.** Put one of them in the learner model slot per condition. Keep the question, code and tutor instructions fixed. Use the original JSON for audits.

## Try it in a minute

Use Python 3.10 or newer. The converter and tests need only the standard library.

```sh
git clone https://github.com/InviteInstitute/vex-lm-context.git
cd vex-lm-context
python3 -m vex_lm_context demo exact
python3 -m vex_lm_context demo missing --view evidence
```

A fictional score of 1,847 kg produces these excerpts.

```text
lm_readable
  weight_cleared: 1847 kg, rung=initial_goal

lm_evidence
Day 1: recorded 1847 kg cleared, 153 kg short of the 2,000 kg goal.
```

[Switch between all nine fictional cases on GitHub Pages](https://inviteinstitute.github.io/vex-lm-context/#compare). The examples come from [a Python factory](vex_lm_context/examples.py). No study records or model replies ship with this project.

## Convert a file

Create a new folder outside the repository. These commands use only the fictional cases.

```sh
work=$(mktemp -d)
python3 -m vex_lm_context demo --csv "$work/example.csv"
python3 -m vex_lm_context convert "$work/example.csv" "$work/views.csv"
python3 -m vex_lm_context measure "$work/views.csv"
```

For your own export, replace the input and destination paths. Keep both in private storage. Conversion preserves every other column, including any identifiers. **Neither the CSV nor the two views should be treated as anonymous.**

A CSV needs `day`, `run_id`, `student`, `session`, `run_seq`, `student_run_seq` and `model_output`. A mismatched row, duplicate run or unsupported measurement stops conversion without publishing a partial file. A second conversion refreshes the reserved columns and still requires a new path.

## Use Python directly

```python
from vex_lm_context import parse_model, render
from vex_lm_context.examples import example
import json

model = parse_model(json.dumps(example("exact")))
readable, evidence = render(model)
assert "rung=initial_goal" in readable
assert "met the 2,000 kg goal exactly" in evidence
```

## Explore and verify

| Command | Purpose |
| --- | --- |
| `python3 -m vex_lm_context --help` | List commands and options |
| `python3 -m vex_lm_context measure --help` | Compare UTF-8 bytes or use a local tokenizer |
| `python3 -m vex_lm_context convert --help` | See the optional experimental fields |
| `python3 -m vex_lm_context pilot --help` | Plan matched prompts offline or explicitly request loopback inference |
| `python3 -m vex_lm_context review --help` | Build a private HTML comparison |
| `python3 -m unittest` | Test the conversion, failure cases and experiment tools |

[The guide](docs/quickstart.md) covers reuse, error messages and the Python API. [The reference](docs/reference.md) specifies the Day 1 input profile. [The decision record](docs/decisions/001-evidence.md) explains how the formatter handles uncertainty and differences between conditions. [The experiment guide](docs/experiments.md) shows how to measure cost and review replies separately.

The [upstream learner model](https://github.com/InviteInstitute/agent-lm-packages/tree/78f5e74a9d2eac7baaf57a16c3e7d8c236f54613/goal_strategy) computes indicators. This repository consumes an export. It does not run the simulator or grade a student.

Read [Contributing](CONTRIBUTING.md) before changing a rule. Follow the [privacy and reporting guide](SECURITY.md) when sharing an issue. Use invented examples in every public discussion.
