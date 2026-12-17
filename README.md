# VEX LM Context

VEX LM Context adds two columns to a VEX VR Castle Crasher+ Day 1 CSV. Each gives the tutor a different view of the same run.

| Column | What the tutor sees |
| --- | --- |
| `lm_readable` | Eight indicators grouped by source, with units, flags, test results and provisional levels |
| `lm_evidence` | The recorded result, progress toward the goal and limits on what the replay can show |

The converter reads only `model_output` to produce both views. It runs locally without an LLM. Questions, student code, labels and prior replies do not affect either view.

[Compare all four formats](https://inviteinstitute.github.io/vex-lm-context/#compare) on nine fictional runs. The [example code](vex_lm_context/examples.py) generates each run. The repository contains no study records or model replies.

## Run an example

Use Python 3.10 or later. The converter and its tests use only the standard library.

```sh
git clone https://github.com/InviteInstitute/vex-lm-context.git
cd vex-lm-context
python3 -m vex_lm_context demo gap
```

For a run that cleared 1,847 kg, the two columns contain these lines.

```text
lm_readable
  weight_cleared: 1847 kg, rung=initial_goal

lm_evidence
Day 1: recorded 1847 kg cleared, 153 kg short of the 2,000 kg goal.
```

The label `initial_goal` also applies at exactly 2,000 kg. The evidence view uses the weight to decide whether the run met the goal. If the score is missing, the gap is unknown.

```sh
python3 -m vex_lm_context demo exact
python3 -m vex_lm_context demo missing --view evidence
```

## Convert a CSV

**Keep both files private.** The output retains identifiers and all other source columns. The two new columns can also reveal details about individual runs.

These commands create a temporary directory and convert the nine fictional runs.

```sh
work=$(mktemp -d)
python3 -m vex_lm_context demo --csv "$work/example.csv"
python3 -m vex_lm_context convert "$work/example.csv" "$work/views.csv"
python3 -m vex_lm_context measure "$work/views.csv"
```

For your own export, replace the paths in `convert`. Use a new output filename each time. The converter refreshes both columns if they already exist.

The [input file](docs/reference.md) must include `day`, `run_id`, `student`, `session`, `run_seq`, `student_run_seq` and `model_output`. If a row fails validation or a run ID repeats, the converter writes no final file.

## Use the Python API

```python
from vex_lm_context import parse_model, render
from vex_lm_context.examples import example
import json

model = parse_model(json.dumps(example("exact")))
readable, evidence = render(model)
assert "rung=initial_goal" in readable
assert "met the 2,000 kg goal exactly" in evidence
```

## Compare formats

Use one field per condition. Keep the question, code and tutor instructions fixed.

| Field | Use |
| --- | --- |
| `model_output` | Check the original JSON, including identifiers and metadata. |
| `lm_minified` | Measure the effect of removing whitespace outside JSON strings. |
| `lm_readable` | Check each measurement and its source. |
| `lm_evidence` | Give the tutor a summary that includes the goal calculation. |

The [learner model](https://github.com/InviteInstitute/agent-lm-packages/tree/78f5e74a9d2eac7baaf57a16c3e7d8c236f54613/goal_strategy) computes the indicators. The converter reads its export. It does not run the simulator or grade students.

## Commands and guides

| Command | Guide |
| --- | --- |
| `python3 -m vex_lm_context --help` | [Quickstart, Python API and common errors](docs/quickstart.md) |
| `python3 -m vex_lm_context convert --help` | [Evidence rules](docs/decisions/001-evidence.md) and [optional fields](docs/experiments.md#question-aware-views) |
| `python3 -m vex_lm_context measure --help` | [Count bytes or tokens](docs/experiments.md#measure-length) |
| `python3 -m vex_lm_context pilot --help` | [Prepare prompts or request local replies](docs/experiments.md#plan-a-paired-comparison) |
| `python3 -m vex_lm_context review --help` | [Review replies in private HTML](docs/experiments.md#review-the-claims) |
| `python3 -m unittest` | [Test the converter and experiment tools](CONTRIBUTING.md) |

Use fictional examples in public issues and pull requests. [Report suspected leaks privately](SECURITY.md#report-privately).
