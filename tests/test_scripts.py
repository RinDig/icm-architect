import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ScriptTests(unittest.TestCase):
    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_unknown_quote_source_fails_without_position(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sources" / "raw").mkdir(parents=True)
            (root / "concept.md").write_text(
                '"A quoted line" (missing-source)\n', encoding="utf-8"
            )

            result = self.run_script("quotes.py", root)

        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown source key 'missing-source'", result.stdout)

    def test_markdown_link_with_title_is_validated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "index.md").write_text(
                '[Existing](target.md "A title")\n', encoding="utf-8"
            )
            (root / "target.md").write_text("# Target\n", encoding="utf-8")

            result = self.run_script("links.py", root)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 broken", result.stdout)

    def test_skip_without_folder_reports_usage_error(self):
        result = self.run_script("links.py", "--skip")

        self.assertEqual(result.returncode, 1)
        self.assertIn("--skip requires a folder", result.stderr)


if __name__ == "__main__":
    unittest.main()
