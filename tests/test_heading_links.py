import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "links.py"


class HeadingLinksTest(unittest.TestCase):
    def test_heading_link_is_checked_and_included_in_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "start.md").write_text("## Read [the guide](guide.md)\n", encoding="utf-8")
            graph = root / "graph.jsonl"
            command = [sys.executable, "-I", str(CHECKER), str(root), "--graph", str(graph)]

            missing = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
            self.assertIn("start.md: guide.md", missing.stdout)

            (root / "guide.md").write_text("# Guide\n", encoding="utf-8")
            subprocess.run(command, check=True, capture_output=True)
            records = [json.loads(line) for line in graph.read_text(encoding="utf-8").splitlines()]
            self.assertIn({"edge": ["start.md", "guide.md"]}, records)
