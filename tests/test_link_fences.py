import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


LINKS = Path(__file__).resolve().parents[1] / "scripts" / "links.py"


class LinkFenceTest(unittest.TestCase):
    def test_only_links_after_the_closing_fence_are_checked(self):
        for mark in ("`", "~"):
            with self.subTest(mark=mark), tempfile.TemporaryDirectory() as folder:
                lines = [
                    mark * 4 + "markdown",
                    mark * 3,
                    "[example](example.md)",
                    mark * 4 + " trailing text",
                    "[another example](another.md)",
                    mark * 5,
                    "[real link](missing.md)",
                ]
                (Path(folder) / "note.md").write_text("\n".join(lines), encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, "-I", str(LINKS), folder],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    "note.md: missing.md",
                    "1 files, 1 links and inputs checked, 1 broken",
                ])
