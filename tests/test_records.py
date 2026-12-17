"""End-to-end file, parser and command tests. Only generated inputs are used."""

import csv
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from vex_lm_context import convert, minify, parse_model, render
from vex_lm_context.examples import CASES, example, write_examples
from vex_lm_context.measure import measure
from vex_lm_context.records import COLUMNS, EXTRAS, IDS, new_output


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, strict=True))


def save(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        csv.writer(stream).writerows(rows)


class ParserTests(unittest.TestCase):
    def test_minify_keeps_strings_and_numeric_lexemes(self):
        raw = r'{ "a" : " hello \"  \u0063\\ ", "b": -0.12000e-02, "c" : [true, null, 1] }'
        expected = r'{"a":" hello \"  \u0063\\ ","b":-0.12000e-02,"c":[true,null,1]}'
        self.assertEqual(minify(raw), expected)
        self.assertEqual(minify(expected), expected)
        self.assertEqual(parse_model(raw), parse_model(expected))
        self.assertEqual(parse_model(expected)["b"], Decimal("-0.0012"))

    def test_malformed_json_and_duplicate_keys(self):
        for raw in (
            "",
            "{}",
            '{"v":NaN}',
            '{"v":Infinity}',
            '{"v":-Infinity}',
            '{"v":{"a":0,"a":0}}',
            '{"v":1, "\\u0076":2}',
            "[]",
            "null",
            '"string"',
            "[]" * 5,
            "[" * 2000 + "]" * 2000,
        ):
            with self.subTest(raw=raw[:30]):
                if raw == "{}":
                    with self.assertRaises(ValueError):
                        render(parse_model(raw))
                else:
                    for fn in (parse_model, minify):
                        with self.assertRaises(ValueError):
                            fn(raw)


class LocalFiles(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.src = self.root / "example with spaces.csv"
        self.out = self.root / "out.csv"
        write_examples(self.src)


class ConversionTests(LocalFiles):
    def test_preserve_all_original_cells_and_reuse(self):
        rows = table(self.src)
        rows[0].extend(["", "arbitrary", "prediction"])
        for i, row in enumerate(rows[1:]):
            row.extend([str(i), 'A,"☂"\r\nnext\nline', "'＝1+1"])
        save(self.src, rows)
        before = self.src.read_bytes()
        self.assertEqual(convert(str(self.src), str(self.out)), len(CASES))
        self.assertEqual(before, self.src.read_bytes())
        output = table(self.out)
        self.assertEqual(output[0], rows[0] + list(COLUMNS))
        self.assertEqual([row[:-2] for row in output], rows)
        replay = self.root / "repeat.csv"
        convert(self.out, replay)
        self.assertEqual(replay.read_bytes(), self.out.read_bytes())
        for row in output[1:]:
            model = parse_model(row[rows[0].index("model_output")])
            self.assertEqual(tuple(row[-2:]), render(model))

    def test_ignore_question_code_and_stale_outputs(self):
        rows = table(self.src)
        for i, row in enumerate(rows):
            insert = (
                ["lm_evidence", "pred", "lm_readable"]
                if i == 0
                else ["stale", "secret", "stale"]
            )
            row[1:1] = insert
            if i:
                row[rows[0].index("question")] = "UNRELATED"
                row[rows[0].index("code")] = "UNRELATED"
        save(self.src, rows)
        convert(self.src, self.out)
        output = table(self.out)
        for name in COLUMNS:
            self.assertEqual(output[0].count(name), 1)
        self.assertEqual(output[1][-2:], list(render(example())))
        self.assertEqual(output[1][1], "secret")

    def test_minimal_csv_without_questions(self):
        rows = table(self.src)
        rows = [row[:-2] for row in rows]
        save(self.src, rows)
        convert(self.src, self.out)
        with self.assertRaisesRegex(ValueError, "missing columns"):
            convert(self.src, self.root / "new.csv", experimental=True)

    def test_experimental_keeps_default_views(self):
        convert(self.src, self.out, experimental=True)
        output = table(self.out)
        self.assertEqual(output[0][-6:], list(COLUMNS + EXTRAS))
        self.assertEqual(output[1][-6:-4], list(render(example())))
        self.assertEqual(
            parse_model(output[1][-4]),
            parse_model(output[1][output[0].index("model_output")]),
        )
        self.assertIn("153 kg", output[1][-3])
        self.assertNotIn("fiction-", output[1][-1])

    def test_no_overwrite_even_during_race(self):
        original = self.src.read_bytes()
        with self.assertRaises(FileExistsError):
            convert(self.src, self.src)
        self.assertEqual(self.src.read_bytes(), original)
        with self.assertRaises(FileExistsError), new_output(self.out) as tmp:
            tmp.write("partial")
            self.out.write_text("another writer")
        self.assertEqual(self.out.read_text(), "another writer")
        self.assertEqual(len(list(self.root.iterdir())), 2)

    def test_symlink_and_interruption(self):
        link = self.root / "dangling"
        link.symlink_to(self.out)
        with self.assertRaises(FileExistsError):
            convert(self.src, link)
        self.assertFalse(self.out.exists())
        with self.assertRaises(KeyboardInterrupt), new_output(self.out) as tmp:
            tmp.write("sensitive")
            raise KeyboardInterrupt
        self.assertEqual(set(self.root.iterdir()), {self.src, link})

    def test_misaligned_and_malformed_rows_leave_no_artifact(self):
        rows = table(self.src)
        broken = [
            [],
            rows[:1],
            [rows[0] + [rows[0][0]]],
            [rows[0][1:]],
            [*rows[:2], rows[1]],
            [*rows[:2], rows[2][:-1]],
        ]
        for name in (*IDS, "model_output", "day"):
            edited = rows[2].copy()
            edited[rows[0].index(name)] = "UNTRUSTED"
            broken.append([*rows[:2], edited])
        for idx, values in enumerate(broken):
            with self.subTest(variant=idx):
                save(self.src, values)
                with self.assertRaises(ValueError) as error:
                    convert(self.src, self.out)
                self.assertNotIn("UNTRUSTED", str(error.exception))
                self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_measure_recomputes_from_json(self):
        n, totals = measure(self.src)
        self.assertEqual(n, len(CASES))
        self.assertEqual(list(totals), ["model_output", "lm_minified", *COLUMNS])
        self.assertEqual(
            measure(self.src, lambda _: 7)[1], dict.fromkeys(totals, 7 * n)
        )
        convert(self.src, self.out)
        self.assertEqual((n, totals), measure(self.out))

    def test_cli_error_does_not_echo_input(self):
        rows = table(self.src)
        rows[1][rows[0].index("model_output")] = (
            '{"sensitive":"UNTRUSTED","sensitive":"UNTRUSTED"}'
        )
        save(self.src, rows)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "vex_lm_context",
                "convert",
                str(self.src),
                str(self.out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("data row 1", result.stderr)
        self.assertNotIn("UNTRUSTED", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(self.out.exists())
