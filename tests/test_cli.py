import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tools = self.root / "_tools"
        self.tools.mkdir()
        for name in ("links.py", "viz.py"):
            shutil.copyfile(SCRIPTS / name, self.tools / name)

    def cli(self, name, *args):
        return subprocess.run([sys.executable, "-I", self.tools / name, *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_invalid_arguments(self):
        for name, args in [
            ("links.py", ["missing"]), ("links.py", ["_tools/links.py"]),
            ("links.py", ["--skip"]), ("links.py", ["--graph"]),
            ("links.py", ["--unknown"]), ("links.py", [".", "extra"]),
            ("viz.py", ["graph.jsonl", "-o"]),
        ]:
            with self.subTest(name=name, args=args):
                run = self.cli(name, *args)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("usage:", run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_empty_directory(self):
        (self.root / "empty").mkdir()
        run = self.cli("links.py", "empty")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("0 files", run.stdout)

    def test_default_root_skips_and_graphs(self):
        (self.root / "page.md").write_text("# Page")
        for folder in ("a", "b"):
            (self.root / folder).mkdir()
            (self.root / folder / "bad.md").write_text("[missing](missing.md)")
        self.assertEqual(self.cli("links.py", ".").returncode, 1)
        run = self.cli("links.py", "--skip", "a", "--graph", "g.jsonl", "--skip", "b")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("1 files", run.stdout)
        shutil.copyfile(self.root / "g.jsonl", self.root / "h.jsonl")
        run = self.cli("viz.py", "g.jsonl", "-o", "custom.html", "h.jsonl")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue((self.root / "custom.html").is_file())
