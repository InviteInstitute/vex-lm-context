"""Verify the documented example, links and publication boundary."""

import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from vex_lm_context.examples import CASES

from .build import ASSETS, ROOT, build, fields, home


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.add(value)
            if key in ("href", "src"):
                self.links.append(value)


class Previews(HTMLParser):
    def __init__(self):
        super().__init__()
        self.outputs = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.current = []

    def handle_data(self, text):
        if self.current is not None:
            self.current.append(text)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.outputs.append("".join(self.current))
            self.current = None


class SiteTests(unittest.TestCase):
    def test_two_default_outputs_and_all_format_choices(self):
        page = Previews()
        page.feed(home())
        base = fields("gap")
        self.assertEqual(page.outputs[:2], [base["readable"], base["evidence"]])
        expected = [text for case in CASES for text in fields(case).values()]
        self.assertEqual(page.outputs[2:], expected)

    def test_worked_example(self):
        source = ROOT / "docs/decisions/001-evidence.md"
        self.assertIn(fields("gap")["evidence"], source.read_text(encoding="utf-8"))

    def test_public_files_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            build(site)
            files = {
                p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()
            }
            self.assertEqual(files, {"index.html", *ASSETS})
            page = Links()
            page.feed((site / "index.html").read_text(encoding="utf-8"))
            for url in page.links:
                target = urlsplit(url)
                if target.scheme == "https":
                    self.assertEqual(target.hostname, "github.com")
                    continue
                self.assertIn(target.path or "index.html", files)
                if target.fragment:
                    self.assertIn(target.fragment, page.ids)
            with self.assertRaises(FileExistsError):
                build(site)
