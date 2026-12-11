import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LINKS = REPO_ROOT / "scripts" / "links.py"
QUOTES = REPO_ROOT / "scripts" / "quotes.py"


def run_py(script, *args):
    return subprocess.run(
        [sys.executable, "-I", str(script), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class ScriptFixesTests(unittest.TestCase):
    def test_links_missing_root_exits_nonzero(self):
        res = run_py(LINKS, REPO_ROOT / "does_not_exist_12345")
        self.assertNotEqual(res.returncode, 0)

    def test_links_skips_gitignored_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
            (root / "ignored.md").write_text("[broken](missing.md)\n", encoding="utf-8")
            (root / "valid.md").write_text("# Valid\n", encoding="utf-8")
            res = run_py(LINKS, root)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("1 files", res.stdout)
            self.assertIn("0 broken", res.stdout)

    def test_links_passes_on_skill_repo(self):
        res = run_py(LINKS, REPO_ROOT)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("0 broken", res.stdout)

    def test_quotes_missing_root_exits_nonzero(self):
        res = run_py(QUOTES, REPO_ROOT / "does_not_exist_12345")
        self.assertNotEqual(res.returncode, 0)

    def test_quotes_matches_unicode_accents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sources" / "raw").mkdir(parents=True)
            (root / "concepts").mkdir(parents=True)
            phrase = "Información pública para mañana y niño."
            (root / "sources" / "raw" / "entrevista.txt").write_text(
                unicodedata.normalize("NFC", phrase), encoding="utf-8"
            )
            nfd_note = f'# Nota\n\n"{unicodedata.normalize("NFD", phrase)}" (entrevista)\n'
            (root / "concepts" / "nota.md").write_text(nfd_note, encoding="utf-8")
            res = run_py(QUOTES, root)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("1 quotes checked", res.stdout)


if __name__ == "__main__":
    unittest.main()
