import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class AssetLinkTests(unittest.TestCase):
    def test_viewer_keeps_fragment_when_rebasing_an_asset_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            (root / "report #1.pdf").touch()
            (root / "note.md").write_text(
                "[page](report%20%231.pdf#page=3)\n"
                "[file](report%20%231.pdf)\n"
                "[search](<report%20%231.pdf#search=annual report>)\n",
                encoding="utf-8",
            )
            graph = Path(tmp) / "graph.jsonl"
            viewer = Path(tmp) / "viz.html"
            subprocess.run([sys.executable, "-I", SCRIPTS / "links.py", root, "--graph", graph], check=True)
            subprocess.run([sys.executable, "-I", SCRIPTS / "viz.py", graph, "-o", viewer], check=True)
            data = viewer.read_text(encoding="utf-8").split("window.BUNDLE = ", 1)[1]
            bundle, _ = json.JSONDecoder().raw_decode(data)
            self.assertEqual(
                bundle["bodies"]["note"],
                "[page](workspace/report%20%231.pdf#page=3)\n"
                "[file](workspace/report%20%231.pdf)\n"
                "[search](<workspace/report%20%231.pdf#search=annual report>)\n",
            )
