# Contributing

Use a short-lived branch and open a pull request against `main`. Only submit code, documentation and invented examples. Read [Privacy and reporting](SECURITY.md) before sharing anything.

## Find the right file

| Change | Start here |
| --- | --- |
| Change the schema, numeric bounds or allowed channels | `vex_lm_context/schema.py` |
| Change source grouping, evidence selection or wording | `vex_lm_context/formats.py` |
| Change CSV validation or minification | `vex_lm_context/records.py` |
| Extend a fictional case or token measurement | `vex_lm_context/examples.py` or `measure.py` |
| Change optional experimental prompts or offline review | `vex_lm_context/focus.py` or `pilot.py` |
| Update a guide or page | `docs/`, `SECURITY.md` and `web/` |

When a rule changes, add a synthetic case that fails before the change, check both outputs, and update the [decision record](docs/decisions/001-evidence.md) and [input reference](docs/reference.md). Keep experimental interventions separate.

## Run the checks

```sh
python3 -m unittest
python3 -m vex_lm_context demo exact
```

For formatting and lint, use `ruff format --check .` and `ruff check .`. The site needs Python 3.11 or newer. In a virtual environment, run the following from the root.

```sh
python3 -m pip install --require-hashes -r web/requirements.txt
python3 -m unittest web.test_build
python3 -m web.build _site
python3 -m http.server 8000 --bind 127.0.0.1 --directory _site
```

Open [the local site](http://127.0.0.1:8000/). Use a fresh directory for each build. Check keyboard selection, the copy button, all nine scenarios, and narrow screens. The builder renders only the specified guides, templates, assets and fictional examples. It never accepts a CSV. The site includes [Hanken Grotesk](https://fontsource.org/fonts/hanken-grotesk) from Fontsource 5.3.1 under its [font license](web/fonts/OFL.txt).

GitHub Actions tests pull requests on hosted runners. A passing build on `main` publishes only the generated site directory to GitHub Pages. Review every filename and diff before pushing. Keep datasets, logs, output screens and local review files outside the clone.
