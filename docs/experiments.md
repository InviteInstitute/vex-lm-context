# Experiments

Start with a paired comparison. Give the tutor the same question, code, instructions and decoding settings twice. Change only the context field, then check what the tutor gets right. Measure length separately.

All examples here use fictional inputs. Keep real input, prompts, replies, token counts and review pages in approved private storage.

## Measure length

In a fresh shell at the repository root, create the example file.

```sh
work=$(mktemp -d)
python3 -m vex_lm_context demo --csv "$work/example.csv"
python3 -m vex_lm_context measure "$work/example.csv"
```

The command validates each row and recomputes the four fields from `model_output`. It reports the total, mean per row and relative change in total length against the original. By default it counts UTF-8 bytes, including spaces and line breaks inside the cell. CSV quoting, the rest of the prompt and any chat template are outside this measurement.

For token counts, install the optional tokenizer library in an isolated environment and supply a local tokenizer file. This example pins one tested version. No model weights are required.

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

The first two added fields are still `lm_readable` and `lm_evidence`. The option then writes four extra fields. It requires `question` and `code`.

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

Open `plan.html` locally. The default pair puts the same code and question around `readable` and `evidence`. The file contains prompts only. No inference request occurs. The review is script-free and uses no external assets. It contains private text whenever the source does.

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

Only use an approved local server. Verify its logging, retention and upstream connections yourself. A loopback address alone cannot tell you whether that service forwards a prompt. Both `--port` and `--model` are required to send any requests. The example assumes a compatible server you already run on your own machine.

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

For a study, specify the primary outcome and exclusions in advance. Keep the same cases across conditions, randomize or counterbalance order, blind reviewers to the field names, and retain missing or truncated answers as explicit outcomes. The built-in review is for debugging and shows condition names. It does not implement blinding, sample selection, significance tests or automatic grading.
