"""End-to-end smoke tests for workspace helper scripts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class WorkspaceSmokeTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_script(self, name, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-I", "-B",
             str(SCRIPTS / name), *map(str, args)],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(
            result.returncode,
            expected,
            result.stdout + result.stderr,
        )
        return result

    def test_index_links_and_visualization_pipeline(self):
        self.write("notes/first.md", "# First\n\n[Second](second.md)\n")
        self.write("notes/second.md", "# Second\n")

        notes = self.root / "notes"
        graph = self.root / "graph.jsonl"
        html = self.root / "viz.html"

        self.run_script("index.py", notes)

        catalog = (notes / "_index.md").read_text(encoding="utf-8")
        self.assertIn("[First](first.md)", catalog)
        self.assertIn("[Second](second.md)", catalog)

        self.run_script("links.py", self.root, "--graph", graph)

        records = [
            json.loads(line)
            for line in graph.read_text(encoding="utf-8").splitlines()
        ]

        self.assertIn(
            {"edge": ["notes/first.md", "notes/second.md"]},
            records,
        )

        self.run_script("viz.py", graph, "-o", html)

        rendered = html.read_text(encoding="utf-8")
        self.assertIn("<!DOCTYPE html>", rendered)
        self.assertIn('"source": "notes/first"', rendered)
        self.assertIn('"target": "notes/second"', rendered)

    def test_broken_link_fails_validation(self):
        self.write("note.md", "# Note\n\n[Missing](missing.md)\n")

        result = self.run_script("links.py", self.root, expected=1)
        self.assertIn("missing.md", result.stdout)

    def test_quote_validation_accepts_and_rejects(self):
        self.write(
            "sources/raw/interview.txt",
            "The workspace stores its state in plain files.\n",
        )

        self.write(
            "notes/claim.md",
            '# Claim\n\n"The workspace stores its state" (interview)\n',
        )

        self.run_script("quotes.py", self.root)

        self.write(
            "notes/claim.md",
            '# Claim\n\n"The workspace requires a database" (interview)\n',
        )

        self.run_script("quotes.py", self.root, expected=1)


if __name__ == "__main__":
    unittest.main()
