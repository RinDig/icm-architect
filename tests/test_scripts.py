"""Hermetic tests for the four validation scripts under scripts/.

Run from the repository root:
    python3 -I -m unittest discover -s tests -v

Every fixture is built in a temporary directory and every script is run as a real
subprocess through sys.executable, so nothing here touches the network or writes
into the repository. Python 3.9 compatibility is exercised by CI (.github/
workflows/ci.yml), since only Python 3.15 is available on the development host.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def run(script, *args):
    """Run a script with the same interpreter, isolated, and capture its output."""
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPTS / script)] + [str(a) for a in args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class LinksTest(unittest.TestCase):
    def test_valid_fixture_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "AGENTS.md", "# Agents\n\nSee [the note](notes/a.md).\n\n@notes/a.md\n")
            write(root / "notes" / "a.md", "# A note\n\nNothing to check.\n")
            proc = run("links.py", root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 broken", proc.stdout)

    def test_missing_root_exits_non_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run("links.py", Path(tmp) / "does-not-exist")
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("not an existing directory", proc.stderr.lower())
            self.assertNotIn("Traceback", proc.stderr)

    def test_regular_file_as_root_exits_non_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "README.md", "# Not a folder\n")
            proc = run("links.py", root / "README.md")
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("not an existing directory", proc.stderr.lower())
            self.assertNotIn("Traceback", proc.stderr)

    def test_unknown_flag_exits_non_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run("links.py", "--bogus", Path(tmp))
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn("Traceback", proc.stderr)

    def test_skip_without_value_exits_non_zero(self):
        proc = run("links.py", "--skip")
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)

    def test_graph_without_value_exits_non_zero(self):
        proc = run("links.py", "--graph")
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)

    def test_broken_link_in_heading_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "AGENTS.md", "# [broken](does-not-exist.md)\n")
            proc = run("links.py", root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("does-not-exist.md", proc.stdout)
            self.assertIn("1 broken", proc.stdout)

    def test_graph_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "AGENTS.md", "# Agents\n\nSee [the note](notes/a.md).\n")
            write(root / "notes" / "a.md", "# A note\n")
            graph = root / "graph.jsonl"
            proc = run("links.py", root, "--graph", graph)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            lines = [json.loads(line) for line in graph.read_text(encoding="utf-8").splitlines()]
            self.assertIn("root", lines[0])
            self.assertTrue(any("node" in item for item in lines))


class QuotesTest(unittest.TestCase):
    def _bundle(self, tmp, quote):
        root = Path(tmp)
        write(root / "sources" / "raw" / "source.md",
              "The quick brown fox jumps over the lazy dog.\n")
        write(root / "concept.md", 'The line reads ' + quote + ' (source).\n')
        return root

    def test_real_ascii_quote_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._bundle(tmp, '"The quick brown fox jumps over the lazy dog."')
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("ok:", proc.stdout)

    def test_invented_ascii_quote_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._bundle(tmp, '"An entirely invented sentence about zebras."')
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("problem(s)", proc.stdout)

    def test_invented_non_latin_quote_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "sources" / "raw" / "source.md", "真正的句子在这里。\n")
            write(root / "concept.md",
                  '他写道："这是一段完全编造的假句子。" (source)\n')
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("problem(s)", proc.stdout)

    def test_real_non_latin_quote_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "sources" / "raw" / "source.md", "真正的句子在这里。\n")
            write(root / "concept.md", '原文是："真正的句子在这里。" (source)\n')
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_keep_out_phrase_outside_raw_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "sources" / "raw" / "source.md", "A clean source line.\n")
            write(root / "_meta" / "keep-out.txt", "forbidden phrase\n")
            write(root / "note.md", "This note mentions the Forbidden Phrase.\n")
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("keep-out.txt", proc.stdout)

    def test_quote_with_no_words_left_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "sources" / "raw" / "source.md", "The quick brown fox.\n")
            write(root / "concept.md", 'A quote: "——！" (source)\n')
            proc = run("quotes.py", root)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("no words left to check", proc.stdout)


class IndexTest(unittest.TestCase):
    def test_writes_index_and_skips_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "shelf"
            write(folder / "note-one.md",
                  "---\ntitle: First Note\ndescription: A note.\nstatus: done\n---\n# First\n")
            write(folder / "AGENTS.md", "# Agents\n")
            write(folder / "record" / "CONTEXT.md", "---\ntitle: Record One\n---\n# Record\n")
            proc = run("index.py", folder)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            index = (folder / "_index.md").read_text(encoding="utf-8")
            self.assertIn("# Shelf", index)
            self.assertIn("First Note", index)
            self.assertIn("Record One", index)
            self.assertNotIn("Agents", index)


class VizTest(unittest.TestCase):
    def test_output_flag_without_value_exits_non_zero(self):
        proc = run("viz.py", "-o")
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)

    def test_writes_html_from_a_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "AGENTS.md", "# Agents\n\nSee [the note](notes/a.md).\n")
            write(root / "notes" / "a.md", "# A note\n")
            graph = root / "graph.jsonl"
            linked = run("links.py", root, "--graph", graph)
            self.assertEqual(linked.returncode, 0, linked.stdout + linked.stderr)
            out = root / "viz.html"
            proc = run("viz.py", graph, "-o", out)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            html = out.read_text(encoding="utf-8")
            self.assertTrue(html.startswith("<!DOCTYPE html>"))
            self.assertIn("cytoscape", html)


if __name__ == "__main__":
    unittest.main()
