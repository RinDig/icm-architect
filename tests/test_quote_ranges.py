import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "quotes.py"


class QuoteRangeTests(unittest.TestCase):
    def check_quotes(self, source, citation):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "sources" / "raw"
            raw.mkdir(parents=True)
            (raw / "source.txt").write_text(source, encoding="utf-8")
            (root / "note.md").write_text(citation, encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-I", str(SCRIPT), str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=10,
            )

    def test_reversed_pages_do_not_verify_a_quote(self):
        source = "Page 1\nUnrelated text.\nPage 2\nThe real quote.\n"
        result = self.check_quotes(source, '"The real quote" (source pp 2-1)\n')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("page range ends before it starts", result.stdout)

    def test_reversed_nearby_timestamps_do_not_verify_a_quote(self):
        source = "[00:10] The real quote.\n[00:20] Unrelated text.\n"
        result = self.check_quotes(source, '"The real quote" (source 00:20-00:10)\n')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("timestamp range ends before it starts", result.stdout)

    def test_ordered_ranges_still_verify(self):
        cases = [
            ("Page 1\nThe real\nPage 2\nquote.\n", "pp 1-2"),
            ("[00:10] The real\n[00:20] quote.\n", "00:10-00:20"),
        ]
        for source, position in cases:
            with self.subTest(position=position):
                result = self.check_quotes(source, f'"The real quote" (source {position})\n')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("1 quotes checked", result.stdout)
