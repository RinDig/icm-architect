import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class GraphIdsTest(unittest.TestCase):
    def test_same_named_workspaces_keep_notes_and_cross_workspace_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            graphs = []
            for team in ("team-a", "team-b"):
                workspace = root / team / "projects" / "demo"
                workspace.mkdir(parents=True)
                body = f"# {team}\n\n"
                if team == "team-a":
                    body += "[Other](../../../team-b/projects/demo/note.md)\n"
                (workspace / "note.md").write_text(body, encoding="utf-8")
            for team in ("team-a", "team-b"):
                workspace = root / team / "projects" / "demo"
                graph = root / f"{team}.jsonl"
                subprocess.run([sys.executable, "-I", str(SCRIPTS / "links.py"), str(workspace),
                                "--graph", str(graph)], check=True, capture_output=True)
                graphs.append(str(graph))

            html = root / "viz.html"
            subprocess.run([sys.executable, "-I", str(SCRIPTS / "viz.py"), *graphs, graphs[0],
                            "-o", str(html)], check=True, capture_output=True)
            payload = html.read_text(encoding="utf-8").split("window.BUNDLE = ", 1)[1]
            bundle = json.JSONDecoder().raw_decode(payload)[0]
            self.assertEqual(len(bundle["nodes"]), 2)
            nodes = {entry["data"]["label"]: entry["data"]["id"] for entry in bundle["nodes"]}
            first, second = nodes["team-a"], nodes["team-b"]
            self.assertNotEqual(first, second)
            self.assertIn(f"[Other](/{second}.md)", bundle["bodies"][first])
            self.assertIn("# team-b", bundle["bodies"][second])
            self.assertEqual([(edge["data"]["source"], edge["data"]["target"])
                              for edge in bundle["edges"]], [(first, second)])
