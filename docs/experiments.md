# Experiments

Change only the context field. Keep the question, code, instructions and model settings fixed. Check the answers before you compare lengths.

All examples here use fictional inputs. Keep real input, prompts, replies, token counts and review pages in approved private storage.

## Measure length

In a fresh shell at the repository root, create the example file.

```sh
work=$(mktemp -d)
python3 -m vex_lm_context demo --csv "$work/example.csv"
python3 -m vex_lm_context measure "$work/example.csv"
```

The command checks each row and derives all four formats from `model_output`. It reports totals, means per row and percentage changes from the original.

The default count includes UTF-8 bytes for spaces and line breaks in each cell. It excludes CSV quotes, other prompt text and the chat template.

For token counts, install the library in a virtual environment. Supply a local tokenizer file. You do not need model weights.

```sh
python3 -m pip install tokenizers==0.23.3
python3 -m vex_lm_context measure "$work/example.csv" --tokenizer /private/path/tokenizer.json
```

The counter disables padding, truncation and added special tokens. It opens the file you specify. It never looks up a remote model name. Record the tokenizer revision, library version and whether the original JSON was pretty-printed. For another tokenizer, supply your own counting function.

```python
from vex_lm_context.measure import measure

# Python character count as a minimal example of the callback contract
rows, totals = measure("example.csv", size=len)
print(rows, totals)
```

A provider's prompt token count includes more than this field. Measure complete prompts separately. A change in prompt length alone says nothing about correctness.

## Question-aware views

```sh
python3 -m vex_lm_context convert "$work/example.csv" "$work/extra.csv" --experimental
```

The command requires `question` and `code`. It adds four fields after `lm_readable` and `lm_evidence`.

| Extra field | Intended use |
| --- | --- |
| `lm_minified` | A lossless baseline for whitespace savings. It retains identifiers. |
| `lm_focused` | A subset of facts selected with English patterns for the score, island, displacement, plow or separate tests. An empty string means no applicable facts were selected. |
| `pairing_review` | A cue to inspect an explicitly reported score that differs from the reading, or a distance command described alongside a lone continuous drive. This does not prove a bad join. |
| `tutor_input` | An experimental prompt that may ask for clarification, answer a goal question or request an observation. It may change several parts of the task at once. |

For a pairing warning, `lm_focused` stays empty. The prompt uses the warning to request clarification. General rule questions can also return no run evidence. A keyword can be ambiguous and the rules can miss paraphrases or non-English questions. Inspect omissions and false matches before drawing conclusions.

In Python, `prepare` from `vex_lm_context.focus` takes a decoded model, question and code. It returns an object with `evidence`, `review` and `prompt`. It runs locally and uses no LLM.

## Plan a paired comparison

```sh
python3 -m vex_lm_context pilot "$work/example.csv" "$work/plan.jsonl" --limit 9
python3 -m vex_lm_context review "$work/plan.jsonl" "$work/plan.html"
```

Open `plan.html` locally. The two prompts differ only in the context field. The command sends no requests. The page loads no scripts or remote files. Keep it private.

`--limit` takes the first N records in order and defaults to 1. The whole input must validate. Prepare a private subset first if you want a different sample. For a broader prompt inspection, use a new filename.

```sh
python3 -m vex_lm_context pilot "$work/example.csv" "$work/variants.jsonl" --limit 9 \
  --views none readable evidence focused focused-last clarify handoff
```

| Condition | Change |
| --- | --- |
| `none` | Leave the context slot empty. |
| `readable`, `evidence` | Fill the same slot with one of the two default views. |
| `focused` | Insert the topic selection or pairing warning. |
| `focused-last` | Move the same focused text after the question. |
| `clarify` | Keep that order and add a conflict-handling instruction. |
| `handoff` | Use the separate question-aware prompt in full. |

The pilot excludes the raw and minified objects from its built-in prompts because those contain identifiers. Code and questions can still contain private information. The output has one JSON object per condition per case, with a 1-based `case` number, `view` and `prompt`. Keep the order fixed to interpret case numbers.

## Optional local inference

Use an approved local server. Check where it sends prompts and how long it keeps logs. A local service can forward requests.

The client sends requests only if you supply both `--port` and `--model`. This example assumes a compatible server on your machine.

```sh
python3 -m vex_lm_context pilot "$work/example.csv" "$work/replies.jsonl" \
  --limit 2 --port 8080 --model YOUR_LOCAL_MODEL
python3 -m vex_lm_context review "$work/replies.jsonl" "$work/replies.html"
```

The client posts one user message at a time to `http://127.0.0.1:PORT/v1/chat/completions`. It ignores proxy settings and does not follow redirects. It requests temperature 0, seed 42 and a maximum of 128 generated tokens. Backends can differ in how they honor those settings. Responses must be non-streaming JSON with a text `choices[0].message.content`. The output adds `model`, `answer`, `finish` and `prompt_tokens` when available.

The client has a 180-second connection and read timeout and a 1 MiB response cap. A failed request prevents publication of the final file. The server may already have processed earlier requests. Retry only when appropriate.

## Review the claims

Check correctness before comparing style or length. A reviewer can inspect the synthetic summary, open the matching prompt, and mark each response against the same questions.

| Check | What counts as a failure |
| --- | --- |
| Recorded score | Invents kilograms, treats an absent outcome as zero, or declares success without an end event |
| Goal arithmetic | Misses an inclusive threshold, gives a wrong gap or confuses the main goal with the optional challenge |
| Source | Reports a simulated endpoint over a usable observation, equates coverage with weight or claims a confirmed pickup |
| Relevance | Imports an unrelated failure into a general question or ignores an explicit mismatch |
| Support | Attributes a program property to the learner or gives an unsupported diagnosis |

Before a study, define the primary outcome and exclusions. Use the same cases in each condition. Randomize or counterbalance the order. Hide field names from reviewers. Record missing and truncated answers.

The review page shows condition names for debugging. It does not select cases, blind reviewers, test significance or grade answers.
