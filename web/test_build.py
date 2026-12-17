"""Verify the documented example, links and publication boundary."""

import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from .build import ASSETS, PAGES, ROOT, build, fields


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


class SiteTests(unittest.TestCase):
    def test_worked_example(self):
        source = ROOT / PAGES["evidence"][1]
        self.assertIn(fields("gap")["evidence"], source.read_text(encoding="utf-8"))

    def test_public_files_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            build(site)
            html = {"index.html", *(f"{name}.html" for name in PAGES)}
            files = {
                p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()
            }
            self.assertEqual(files, html | set(ASSETS))
            parsed = {}
            for name in html:
                page = Links()
                page.feed((site / name).read_text(encoding="utf-8"))
                parsed[name] = page
            for name, page in parsed.items():
                for url in page.links:
                    target = urlsplit(url)
                    if target.scheme == "https":
                        self.assertEqual(target.hostname, "github.com")
                        continue
                    file = target.path or name
                    self.assertIn(file, files)
                    if target.fragment:
                        self.assertIn(target.fragment, parsed[file].ids)
            with self.assertRaises(FileExistsError):
                build(site)
