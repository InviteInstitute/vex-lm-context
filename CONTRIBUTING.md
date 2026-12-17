# Contributing

Use fictional examples only. Keep data, logs, screenshots and review files outside the repository. Read the [privacy guide](SECURITY.md) before you submit a change.

## Source files

| Task | File |
| --- | --- |
| Check fields, units and limits | `vex_lm_context/schema.py` |
| Format the two views | `vex_lm_context/formats.py` |
| Validate CSV rows or minify JSON | `vex_lm_context/records.py` |
| Create examples | `vex_lm_context/examples.py` |
| Count bytes or tokens | `vex_lm_context/measure.py` |
| Prepare prompts and review replies | `vex_lm_context/focus.py` and `vex_lm_context/pilot.py` |
| Edit guides or the public page | `docs/`, `SECURITY.md` and `web/` |

## Change a rule

1. Create a branch from `main`.
2. Add a fictional case that fails under the old rule.
3. Update the rule and check both views.
4. Update the [evidence rules](docs/decisions/001-evidence.md) and [input reference](docs/reference.md).

Keep experimental prompts separate from the default views.

## Run the checks

Use Python 3.10 or later. Run these commands from the repository root.

```sh
python3 -m unittest
python3 -m vex_lm_context demo exact
ruff format --check .
ruff check .
```

Use a new output directory for each site build.

```sh
python3 -m unittest web.test_build
python3 -m web.build _site
python3 -m http.server 8000 --bind 127.0.0.1 --directory _site
```

Open [the local page](http://127.0.0.1:8000/). Check all nine cases, keyboard controls and the copy button. Repeat the checks on a narrow screen.

Review the file list and diff before you push. Open a pull request against `main`. GitHub Actions runs the tests and publishes the page after the checks pass on `main`.

The site uses fictional examples and [Hanken Grotesk](https://fontsource.org/fonts/hanken-grotesk) from Fontsource 5.3.1. See the [font license](web/fonts/OFL.txt).
