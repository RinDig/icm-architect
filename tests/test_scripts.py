import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LINKS = REPO_ROOT / "scripts" / "links.py"
QUOTES = REPO_ROOT / "scripts" / "quotes.py"
VIZ = REPO_ROOT / "scripts" / "viz.py"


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

    def test_quotes_detects_dropped_spanish_negations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sources" / "raw").mkdir(parents=True)
            (root / "concepts").mkdir(parents=True)
            (root / "sources" / "raw" / "fuente.txt").write_text(
                "El equipo jamás publica datos internos sin revisión previa.\n"
                "El proceso valida cada etapa localmente todos los días.\n",
                encoding="utf-8",
            )
            bad_note = (
                "# Nota\n\n"
                '"El equipo ... publica datos internos" (fuente)\n'
                '"publica datos internos ... revisión previa" (fuente)\n'
            )
            (root / "concepts" / "nota.md").write_text(bad_note, encoding="utf-8")
            bad = run_py(QUOTES, root)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertEqual(bad.stdout.count("a cut drops a negation"), 2, bad.stdout)

            ok_note = '# Nota\n\n"El proceso valida ... todos los días." (fuente)\n'
            (root / "concepts" / "nota.md").write_text(ok_note, encoding="utf-8")
            ok = run_py(QUOTES, root)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_viz_generates_offline_self_contained_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "alpha.md").write_text("---\ntype: concept\n---\n# Alpha\n\nSee [Beta](beta.md).\n", encoding="utf-8")
            (root / "beta.md").write_text("---\ntype: claim\n---\n# Beta\n\n| K | V |\n| - | - |\n| a | 1 |\n", encoding="utf-8")
            graph_file = root / "graph.jsonl"
            viz_file = root / "viz.html"

            r_links = run_py(LINKS, root, "--graph", graph_file)
            self.assertEqual(r_links.returncode, 0, r_links.stdout + r_links.stderr)

            r_viz = run_py(VIZ, graph_file, "-o", viz_file)
            self.assertEqual(r_viz.returncode, 0, r_viz.stdout + r_viz.stderr)
            html = viz_file.read_text(encoding="utf-8")
            self.assertNotIn("cdn.jsdelivr.net", html)
            self.assertNotIn("<script src=", html)
            self.assertIn("renderMarkdown", html)
            self.assertIn('"alpha"', html)
            self.assertIn('"beta"', html)


if __name__ == "__main__":
    unittest.main()
