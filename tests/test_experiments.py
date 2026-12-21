"""Check optional routing, request boundaries and untrusted replies."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from vex_lm_context import render
from vex_lm_context.examples import example
from vex_lm_context.focus import prepare
from vex_lm_context.pilot import VIEWS, pilot, prompts, review

from .test_formats import item
from .test_records import LocalFiles, save, table


class FocusTests(unittest.TestCase):
    def test_irrelevant_or_generic_questions(self):
        for q in (
            "",
            "Help!",
            "What score is the target?",
            "Define an island.",
            "How do loops work?",
        ):
            bundle = prepare(example(), q, "")
            self.assertEqual(bundle.evidence, "")
            self.assertNotIn("1847", bundle.prompt)
            self.assertNotIn("fiction-", bundle.prompt)
        self.assertIn("Ask one question", prepare(example(), "Help!", "").prompt)

    def test_topic_selection_and_normalization(self):
        focused = prepare(example(), "Ｄid MY robot meet the goal?", "").evidence
        self.assertIn("153 kg short", focused)
        self.assertNotIn("magnet", focused)
        self.assertNotIn("island", focused)
        focused = prepare(
            example("conflict"), "Did my robot end on the island?", ""
        ).evidence
        self.assertIn("on the island", focused)
        self.assertNotIn("off", focused)
        self.assertNotIn("1847", focused)
        for case in ("gap", "challenge"):
            bundle = prepare(example(case), "Did this run meet the challenge?", "")
            self.assertIn("One run cannot establish", bundle.evidence)
            self.assertIn("three times in a row", bundle.prompt)
            self.assertNotIn("2500 kg.", bundle.prompt)
        self.assertIn(
            "unknown", prepare(example("missing"), "What was my score?", "").evidence
        )
        self.assertNotIn(
            "kg short", prepare(example("partial"), "Did I meet the goal?", "").evidence
        )

    def test_mismatches_request_review_without_a_diagnosis(self):
        for q, code, expected in [
            ("My score was 9,876 kg. Is this the goal?", "", "9876"),
            ("My score is zero.", "", "0 kg"),
            ("We added drive for 71 mm.", "when started\ndrive rev", "program version"),
        ]:
            bundle = prepare(example(), q, code)
            self.assertIn(expected, bundle.review)
            self.assertFalse(bundle.evidence)
            self.assertIn("discrepancy", bundle.prompt)
            self.assertNotIn("2000", bundle.prompt)
        self.assertFalse(prepare(example(), "My score is 1,847.", "").review)
        self.assertFalse(prepare(example("missing"), "My score is zero.", "").review)

    def test_estimates_and_program_cues(self):
        q = "Could my magnet lift the plow?"
        code = "wait until check\nenergize magnet to boost"
        m = example()
        m["fidelity"]["flags"] = "wait_until_unmet"
        item(m, "plow_proximity_execution").update(rung="not_armed", value=None)
        self.assertIn("preceding wait", prepare(m, q, code).evidence)
        m["fidelity"]["flags"] += ";fabricated_motion"
        facts = prepare(m, q, code).evidence
        self.assertIn("withheld", facts)
        self.assertNotIn("preceding wait", facts)
        self.assertIn("unverified", facts)
        self.assertIn(
            "route length", prepare(m, "How far did my robot move?", "").evidence
        )
        self.assertIn(
            "2 valid",
            prepare(example("tests"), "Is it consistent across runs?", "").evidence,
        )

    def test_paired_baseline_changes_only_context(self):
        m = example()
        row = {"question": "a new question?", "code": "test", "pred": "NEVER"}
        cells = render(m)
        pair = dict(prompts(row, m, cells, ("readable", "evidence")))
        for content in pair.values():
            self.assertIn("three times in a row", content)
            self.assertNotIn("2500", content)
            self.assertNotIn("NEVER", content)
            self.assertNotIn("EXAMPLE", content)
        self.assertEqual(
            pair["readable"].replace(json.dumps(cells[0]), "X"),
            pair["evidence"].replace(json.dumps(cells[1]), "X"),
        )


class PilotTests(LocalFiles):
    def test_no_connection_by_default_and_html_is_inert(self):
        path = self.root / "plan.jsonl"
        with patch("vex_lm_context.pilot.HTTPConnection") as conn:
            self.assertEqual(
                pilot(self.src, path, selected=VIEWS, limit=2), 2 * len(VIEWS)
            )
            conn.assert_not_called()
        rows = path.read_text().splitlines()
        payload = json.loads(rows[0])
        payload.update(
            answer="</pre><script>x</script>",
            prompt="<img src=x>",
            model="<a href=bad>",
            finish="<input>",
        )
        path.write_text(json.dumps(payload) + "\n" + "\n".join(rows[1:]))
        dest = self.root / "review.html"
        review(path, dest)
        html = dest.read_text()
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Case 2", html)
        for tag in ("<script", "<img", "<a href", "<input"):
            self.assertNotIn(tag, html)
        with self.assertRaises(FileExistsError):
            review(path, dest)

    def test_invalid_settings_and_incomplete_file(self):
        for kwargs in (
            {"model_name": "a"},
            {"port": 1},
            {"port": 0, "model_name": "a"},
            {"limit": 0},
            {"selected": ["bogus"]},
            {"selected": ["evidence", "evidence"]},
        ):
            with self.assertRaises(ValueError):
                pilot(self.src, self.out, **kwargs)
            self.assertFalse(self.out.exists())
        self.src.write_text('{"case": 1}')
        with self.assertRaises(ValueError):
            review(self.src, self.out)
        self.assertFalse(self.out.exists())

    def test_validate_every_record_before_request(self):
        rows = table(self.src)
        rows[-1][rows[0].index("run_id")] = "bad"
        save(self.src, rows)
        with patch("vex_lm_context.pilot.HTTPConnection") as conn:
            with self.assertRaises(ValueError):
                pilot(self.src, self.out, port=1, model_name="example")
            conn.assert_not_called()

    def test_explicit_loopback_and_redirect_rejection(self):
        calls = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                payload = json.loads(
                    self.rfile.read(int(self.headers["Content-Length"]))
                )
                calls.append((self.path, payload))
                if len(calls) > 1:
                    self.send_response(307)
                    self.send_header("Location", "http://127.0.0.1:1/rejected")
                    self.end_headers()
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(
                    json.dumps(
                        {
                            "choices": [
                                {
                                    "message": {"content": "example"},
                                    "finish_reason": "stop",
                                }
                            ],
                            "usage": {"prompt_tokens": 17},
                        }
                    ).encode()
                )

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
            )
            thread.start()
            try:
                params = {
                    "port": server.server_port,
                    "model_name": "test",
                    "selected": ["evidence"],
                }
                pilot(self.src, self.out, **params)
                data = json.loads(self.out.read_text())
                self.assertEqual(data["answer"], "example")
                self.assertEqual(data["prompt_tokens"], 17)
                self.assertEqual(calls[0][0], "/v1/chat/completions")
                self.assertEqual(calls[0][1]["messages"][0]["content"], data["prompt"])
                self.assertNotIn("fiction-gap", data["prompt"])
                failed = self.root / "failure"
                with self.assertRaises(ValueError):
                    pilot(self.src, failed, **params)
                self.assertFalse(failed.exists())
                self.assertEqual(len(calls), 2)
            finally:
                server.shutdown()
                thread.join()
