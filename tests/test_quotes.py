import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import quotes


class QuotesSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        (self.root / "sources" / "raw").mkdir(parents=True)
        (self.root / "_meta").mkdir()
        (self.root / "notes").mkdir()

        # Prevent results from previous tests affecting this test.
        quotes.problems.clear()
        quotes.warnings.clear()
        quotes.cuts.clear()

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_root_fails(self):
        missing = self.root / "missing"

        with patch("sys.argv", ["quotes.py", str(missing)]):
            with self.assertRaises(SystemExit) as exc:
                quotes.main()

        self.assertNotEqual(exc.exception.code, 0)

    def test_file_as_root_fails(self):
        file = self.root / "not-a-directory"
        file.write_text("content")

        with patch("sys.argv", ["quotes.py", str(file)]):
            with self.assertRaises(SystemExit) as exc:
                quotes.main()

        self.assertNotEqual(exc.exception.code, 0)

    def test_parent_traversal_alias_is_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("external source")

        alias = self.root / "_meta" / "sources.txt"
        alias.write_text("external = ../outside.txt\n")

        sources = quotes.load_sources(self.root)

        self.assertNotIn("external", sources)
        self.assertTrue(quotes.problems)

    def test_absolute_alias_is_rejected(self):
        outside = self.root.parent / f"{self.root.name}-outside.txt"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("external source")

        alias = self.root / "_meta" / "sources.txt"
        alias.write_text(f"external = {outside}\n")

        sources = quotes.load_sources(self.root)

        self.assertNotIn("external", sources)
        self.assertTrue(quotes.problems)

    def test_source_symlink_escape_is_rejected(self):
        outside = self.root.parent / f"{self.root.name}-outside.txt"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("external source")

        link = self.root / "sources" / "raw" / "external.txt"

        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable")

        sources = quotes.load_sources(self.root)

        self.assertNotIn("external", sources)
        self.assertTrue(quotes.problems)

    def test_raw_directory_symlink_escape_is_rejected(self):
        external = self.root.parent / f"{self.root.name}-external"
        external.mkdir()
        self.addCleanup(
            lambda: shutil.rmtree(external, ignore_errors=True)
        )
        (external / "source.txt").write_text("external source")

        raw = self.root / "sources" / "raw"
        raw.rmdir()

        try:
            raw.symlink_to(external, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable")

        sources = quotes.load_sources(self.root)

        self.assertFalse(sources)
        self.assertTrue(quotes.problems)

    def test_markdown_symlink_escape_is_rejected(self):
        outside = self.root.parent / f"{self.root.name}-outside.md"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("# External content")

        link = self.root / "notes" / "external.md"

        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable")

        with patch("sys.argv", ["quotes.py", str(self.root)]):
            with self.assertRaises(SystemExit):
                quotes.main()

        self.assertTrue(
            any("outside workspace" in p for p in quotes.problems)
        )

    def test_missing_keep_out_file_is_handled(self):
        patterns = quotes.keep_out_patterns(self.root)
        self.assertEqual(patterns, [])

    def test_missing_raw_directory_is_handled(self):
        raw = self.root / "sources" / "raw"

        for path in raw.iterdir():
            path.unlink()

        raw.rmdir()

        sources = quotes.load_sources(self.root)

        self.assertEqual(sources, {})


    def test_unreadable_source_reports_error(self):
        source = self.root / "sources" / "raw" / "reference.txt"
        source.write_text("A sample source.")

        original_read_text = Path.read_text

        def controlled_read_text(path, *args, **kwargs):
            if path == source:
                raise PermissionError("permission denied")
            return original_read_text(path, *args, **kwargs)

        with patch.object(Path, "read_text", controlled_read_text):
            sources = quotes.load_sources(self.root)

        self.assertNotIn("reference", sources)
        self.assertTrue(
            any("could not read source" in p for p in quotes.problems)
        )

    def test_main_resets_results_between_runs(self):
        alias = self.root / "_meta" / "sources.txt"
        alias.write_text("bad = ../missing.txt\n")

        with patch("sys.argv", ["quotes.py", str(self.root)]):
            with self.assertRaises(SystemExit) as first:
                quotes.main()

        self.assertEqual(first.exception.code, 1)
        self.assertTrue(quotes.problems)

        alias.unlink()

        with patch("sys.argv", ["quotes.py", str(self.root)]):
            quotes.main()

        self.assertEqual(quotes.problems, [])
        self.assertEqual(quotes.warnings, [])
        self.assertEqual(quotes.cuts, [])


    def test_alias_file_symlink_is_rejected(self):
        outside = self.root.parent / f"{self.root.name}-aliases.txt"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("external = reference.txt\n")

        alias = self.root / "_meta" / "sources.txt"
        alias.symlink_to(outside)

        sources = quotes.load_sources(self.root)

        self.assertNotIn("external", sources)
        self.assertTrue(
            any("sources.txt" in p and "symlink" in p for p in quotes.problems)
        )

    def test_keep_out_symlink_is_rejected(self):
        outside = self.root.parent / f"{self.root.name}-keep-out.txt"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("confidential\n")

        keep_out = self.root / "_meta" / "keep-out.txt"
        keep_out.symlink_to(outside)

        patterns = quotes.keep_out_patterns(self.root)

        self.assertEqual(patterns, [])
        self.assertTrue(
            any("keep-out.txt" in p and "symlink" in p for p in quotes.problems)
        )

    
    def test_sources_directory_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            outside = base / "outside"

            root.mkdir()
            outside.mkdir()
            (outside / "source.txt").write_text(
                "External source content",
                encoding="utf-8"
            )

            (root / "sources").symlink_to(
                outside,
                target_is_directory=True
            )

            quotes.problems.clear()
            result = quotes.load_sources(root)

            self.assertEqual(result, {})
            self.assertTrue(
                any("sources/: directory must not be a symlink" in p
                    for p in quotes.problems)
            )


    def test_meta_directory_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "workspace"
            outside = base / "outside"

            root.mkdir()
            outside.mkdir()

            (outside / "sources.txt").write_text(
                "alias=source.txt",
                encoding="utf-8"
            )
            (outside / "keep-out.txt").write_text(
                "secret phrase",
                encoding="utf-8"
            )

            (root / "_meta").symlink_to(
                outside,
                target_is_directory=True
            )

            quotes.problems.clear()

            quotes.load_sources(root)
            patterns = quotes.keep_out_patterns(root)

            self.assertEqual(patterns, [])
            self.assertTrue(
                any("_meta/: directory must not be a symlink" in p
                    for p in quotes.problems)
            )

if __name__ == "__main__":
    unittest.main()
