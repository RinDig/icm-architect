
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "links.py"


class LinksSecurityTests(unittest.TestCase):
    def run_checker(self, root, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(root), *args],
            capture_output=True,
            text=True,
        )

    def test_valid_internal_link_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("[B](b.md)\n")
            (root / "b.md").write_text("# B\n")

            result = self.run_checker(root)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_parent_directory_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()
            outside = base / "outside.md"
            outside.write_text("# Outside\n")
            (root / "a.md").write_text("[Outside](../outside.md)\n")

            result = self.run_checker(root)

            self.assertNotEqual(result.returncode, 0)

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()
            outside = base / "outside.md"
            outside.write_text("# Outside\n")
            (root / "outside-link.md").symlink_to(outside)
            (root / "a.md").write_text("[Outside](outside-link.md)\n")

            result = self.run_checker(root)

            self.assertNotEqual(result.returncode, 0)

    def test_missing_root_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"

            result = self.run_checker(missing)

            self.assertNotEqual(result.returncode, 0)


    def test_input_parent_directory_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()
            outside = base / "outside.md"
            outside.write_text("# Outside\n")
            (root / "a.md").write_text(
                "# Task\n\n## Inputs\n- `../../outside.md`\n"
            )

            result = self.run_checker(root)

            self.assertNotEqual(result.returncode, 0)

    def test_input_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()
            outside = base / "outside.md"
            outside.write_text("# Outside\n")
            (root / "outside-link.md").symlink_to(outside)
            (root / "a.md").write_text(
                "# Task\n\n## Inputs\n- `outside-link.md`\n"
            )

            result = self.run_checker(root)

            self.assertNotEqual(result.returncode, 0)


    def test_graph_refuses_to_overwrite_workspace_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "a.md"
            original = "# Original\n"
            source.write_text(original)

            result = self.run_checker(root, "--graph", str(source))

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(source.read_text(), original)

    def test_graph_missing_directory_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# A\n")
            destination = root / "missing" / "graph.jsonl"

            result = self.run_checker(root, "--graph", str(destination))

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ERROR", result.stdout + result.stderr)

    def test_graph_valid_destination_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()
            (root / "a.md").write_text("# A\n")
            destination = base / "graph.jsonl"

            result = self.run_checker(root, "--graph", str(destination))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(destination.is_file())
            self.assertIn('"root"', destination.read_text())


    def test_graph_refuses_to_overwrite_non_markdown_workspace_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# A\n")
            target = root / "README.txt"
            original = "Do not overwrite this file.\n"
            target.write_text(original)

            result = self.run_checker(root, "--graph", str(target))

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_text(), original)


    def test_scanner_rejects_symlinked_markdown_file_outside_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()

            outside = base / "outside.md"
            outside.write_text("# Outside\n[Missing](missing.md)\n")

            (root / "linked.md").symlink_to(outside)

            result = self.run_checker(root)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside", result.stdout.lower() + result.stderr.lower())


    def test_graph_refuses_workspace_symlink_to_external_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()

            (root / "a.md").write_text("# A\n")
            outside = base / "outside.txt"
            original = "Do not overwrite this file.\n"
            outside.write_text(original)

            graph_link = root / "graph.jsonl"
            graph_link.symlink_to(outside)

            result = self.run_checker(root, "--graph", str(graph_link))

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(outside.read_text(), original)


    def test_graph_refuses_symlinked_parent_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            root.mkdir()

            (root / "a.md").write_text("# A\n")

            outside = base / "outside"
            outside.mkdir()

            destination = outside / "graph.jsonl"
            parent_link = base / "linked-output"
            parent_link.symlink_to(outside, target_is_directory=True)

            result = self.run_checker(
                root,
                "--graph",
                str(parent_link / "graph.jsonl")
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(destination.exists())
            self.assertIn(
                "symlink",
                result.stdout.lower() + result.stderr.lower()
            )


if __name__ == "__main__":
    unittest.main()
